// _kioku_android: the bridge between Kioku's Python code and its Java side
// (io.ankidesk.kioku.KiokuBridge).
//
//   call(method: str, args_json: str) -> str   KiokuBridge.call(), any thread
//   view_handle(id: int) -> int                a global ref to the web view's
//                                              View, for QWindow.fromWinId()
//   release_view_handle(handle: int) -> None   releases the global ref after
//                                              QWindow/container adoption
//   set_handler(callable)                      receives KiokuBridge events (a
//                                              JSON string) on Qt's main thread
//   set_request_handler(callable)              answers KiokuBridge requests (a
//                                              JSON string in, a string out) on
//                                              Qt's main thread while the Java
//                                              side waits

#include <Python.h>

#include <QCoreApplication>
#include <QJniEnvironment>
#include <QJniObject>
#include <QMetaObject>
#include <QSemaphore>
#include <QString>
#include <QThread>
#include <QtCore/private/qjnihelpers_p.h>

#include <atomic>
#include <cstdint>
#include <iterator>
#include <memory>

#include <android/log.h>
#include <dlfcn.h>

static const char *BRIDGE = "io/ankidesk/kioku/KiokuBridge";
static PyObject *event_handler = nullptr;
static PyObject *request_handler = nullptr;

static void native_event(JNIEnv *env, jclass, jstring json) {
    const char *utf8 = env->GetStringUTFChars(json, nullptr);
    if (!utf8) {
        return;
    }
    QByteArray copy(utf8);
    env->ReleaseStringUTFChars(json, utf8);
    QCoreApplication *app = QCoreApplication::instance();
    if (!app) {
        __android_log_print(ANDROID_LOG_WARN, "Kioku", "event before the app exists");
        return;
    }
    QMetaObject::invokeMethod(app, [copy]() {
        PyGILState_STATE gil = PyGILState_Ensure();
        if (event_handler) {
            PyObject *result = PyObject_CallFunction(event_handler, "s", copy.constData());
            if (!result) {
                PyErr_Print();
            }
            Py_XDECREF(result);
        }
        PyGILState_Release(gil);
    }, Qt::QueuedConnection);
}

struct Request {
    QSemaphore done;
    QByteArray reply;
    std::atomic<bool> cancelled{false};
};

// Queued behind the events posted before it, so it sees them handled first.
// On a timeout the Java side gets null and the queued callback is skipped.
static jstring native_request(JNIEnv *env, jclass, jstring json, jint timeout_ms) {
    const char *utf8 = env->GetStringUTFChars(json, nullptr);
    if (!utf8) {
        return nullptr;
    }
    QByteArray copy(utf8);
    env->ReleaseStringUTFChars(json, utf8);
    QCoreApplication *app = QCoreApplication::instance();
    if (!app) {
        return nullptr;
    }
    auto request = std::make_shared<Request>();
    QMetaObject::invokeMethod(app, [copy, request]() {
        if (request->cancelled.load(std::memory_order_acquire)) {
            request->done.release();
            return;
        }
        PyGILState_STATE gil = PyGILState_Ensure();
        if (request_handler && !request->cancelled.load(std::memory_order_acquire)) {
            PyObject *result = PyObject_CallFunction(request_handler, "s", copy.constData());
            if (result && PyUnicode_Check(result)
                && !request->cancelled.load(std::memory_order_acquire)) {
                Py_ssize_t size;
                const char *text = PyUnicode_AsUTF8AndSize(result, &size);
                if (text) {
                    request->reply = QByteArray(text, size);
                }
            }
            if (PyErr_Occurred()) {
                PyErr_Print();
            }
            Py_XDECREF(result);
        }
        PyGILState_Release(gil);
        request->done.release();
    }, Qt::QueuedConnection);
    if (!request->done.tryAcquire(1, timeout_ms)) {
        request->cancelled.store(true, std::memory_order_release);
        return nullptr;
    }
    // Use QJniObject::fromString instead of env->NewStringUTF so 4-byte UTF-8
    // code points (emoji, medical symbols, CJK extensions) are valid UTF-16.
    QJniObject jstr = QJniObject::fromString(QString::fromUtf8(request->reply));
    return static_cast<jstring>(env->NewLocalRef(jstr.object()));
}

// Qt's rule for a thread that waits for Android's UI thread: hold the
// deadlock protector meanwhile. The UI thread's keyboard and accessibility
// queries, which wait for Qt's thread, take it too, and give up when they
// can't (accessibility services such as password managers query all the
// time, TalkBack or not).
static jboolean native_lock_ui(JNIEnv *, jclass) {
    return QtAndroidPrivate::acquireAndroidDeadlockProtector();
}

static void native_unlock_ui(JNIEnv *, jclass) {
    QtAndroidPrivate::releaseAndroidDeadlockProtector();
}

// When the UI thread holds the protector it may be waiting for Qt's thread:
// on that thread, answer it. kioku_answer_ui_thread() is in the platform
// plugin (patches/qtforandroid-ui-thread-deadlock.patch).
static void native_answer_ui(JNIEnv *, jclass) {
    using AnswerFn = void (*)();
    static std::atomic<AnswerFn> cached{nullptr};
    static std::atomic<bool> looked_up{false};
    AnswerFn answer = cached.load(std::memory_order_acquire);
    if (!answer && !looked_up.exchange(true, std::memory_order_acq_rel)) {
        void *plugin = dlopen("libplugins_platforms_qtforandroid_" KIOKU_ANDROID_ABI ".so",
                              RTLD_NOW | RTLD_NOLOAD);
        void *f = dlsym(plugin ? plugin : RTLD_DEFAULT, "kioku_answer_ui_thread");
        if (plugin) {
            dlclose(plugin);
        }
        if (f) {
            answer = reinterpret_cast<AnswerFn>(f);
            cached.store(answer, std::memory_order_release);
        } else {
            __android_log_print(ANDROID_LOG_WARN, "Kioku", "kioku_answer_ui_thread not found");
        }
    }
    QCoreApplication *app = QCoreApplication::instance();
    if (answer && app && QThread::currentThread() == app->thread()) {
        answer();
    }
}

static PyObject *py_call(PyObject *, PyObject *args) {
    const char *method;
    const char *json;
    if (!PyArg_ParseTuple(args, "ss", &method, &json)) {
        return nullptr;
    }
    QString result;
    // the Java side may wait for Android's UI thread
    Py_BEGIN_ALLOW_THREADS
    QJniEnvironment env;
    QJniObject r = QJniObject::callStaticMethod<jstring>(
        BRIDGE, "call", "(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;",
        QJniObject::fromString(QString::fromUtf8(method)).object<jstring>(),
        QJniObject::fromString(QString::fromUtf8(json)).object<jstring>());
    if (env.checkAndClearExceptions()) {
        __android_log_print(ANDROID_LOG_WARN, "Kioku", "JNI exception in KiokuBridge.call(%s)", method);
        result = QStringLiteral("{\"error\":\"JNI exception in KiokuBridge.call\"}");
    } else if (r.isValid()) {
        result = r.toString();
    }
    Py_END_ALLOW_THREADS
    QByteArray utf8 = result.toUtf8();
    return PyUnicode_FromStringAndSize(utf8.constData(), utf8.size());
}

static PyObject *py_view_handle(PyObject *, PyObject *args) {
    int id;
    if (!PyArg_ParseTuple(args, "i", &id)) {
        return nullptr;
    }
    QJniEnvironment env;
    QJniObject view = QJniObject::callStaticObjectMethod(
        BRIDGE, "getView", "(I)Landroid/view/View;", jint(id));
    if (env.checkAndClearExceptions() || !view.isValid()) {
        Py_RETURN_NONE;
    }
    jobject global = env->NewGlobalRef(view.object());
    return PyLong_FromVoidPtr(global);
}

static PyObject *py_release_view_handle(PyObject *, PyObject *args) {
    unsigned long long ptr = 0;
    if (!PyArg_ParseTuple(args, "K", &ptr)) {
        return nullptr;
    }
    if (ptr != 0) {
        QJniEnvironment env;
        env->DeleteGlobalRef(reinterpret_cast<jobject>(static_cast<uintptr_t>(ptr)));
    }
    Py_RETURN_NONE;
}

static PyObject *py_set_handler(PyObject *, PyObject *args) {
    PyObject *handler;
    if (!PyArg_ParseTuple(args, "O", &handler)) {
        return nullptr;
    }
    Py_XINCREF(handler);
    Py_XSETREF(event_handler, handler);
    Py_RETURN_NONE;
}

static PyObject *py_set_request_handler(PyObject *, PyObject *args) {
    PyObject *handler;
    if (!PyArg_ParseTuple(args, "O", &handler)) {
        return nullptr;
    }
    Py_XINCREF(handler);
    Py_XSETREF(request_handler, handler);
    Py_RETURN_NONE;
}

static PyMethodDef methods[] = {
    {"call", py_call, METH_VARARGS, "Call KiokuBridge.call(method, args_json)."},
    {"view_handle", py_view_handle, METH_VARARGS, "Global ref to a web view's View."},
    {"release_view_handle", py_release_view_handle, METH_VARARGS,
     "Release a global ref returned by view_handle()."},
    {"set_handler", py_set_handler, METH_VARARGS, "Set the event callback."},
    {"set_request_handler", py_set_request_handler, METH_VARARGS, "Set the request callback."},
    {nullptr, nullptr, 0, nullptr},
};

static PyModuleDef module = {
    PyModuleDef_HEAD_INIT, "_kioku_android", nullptr, -1, methods,
};

extern "C" PyObject *PyInit__kioku_android(void) {
    QJniEnvironment env;
    const JNINativeMethod natives[] = {
        {"nativeEvent", "(Ljava/lang/String;)V", reinterpret_cast<void *>(native_event)},
        {"nativeRequest", "(Ljava/lang/String;I)Ljava/lang/String;",
         reinterpret_cast<void *>(native_request)},
        {"nativeLockUi", "()Z", reinterpret_cast<void *>(native_lock_ui)},
        {"nativeUnlockUi", "()V", reinterpret_cast<void *>(native_unlock_ui)},
        {"nativeAnswerUi", "()V", reinterpret_cast<void *>(native_answer_ui)},
    };
    if (!env.registerNativeMethods(BRIDGE, natives, std::size(natives))) {
        PyErr_SetString(PyExc_ImportError, "cannot register KiokuBridge's native methods");
        return nullptr;
    }
    return PyModule_Create(&module);
}
