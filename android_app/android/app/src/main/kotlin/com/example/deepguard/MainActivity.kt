package com.example.deepguard

import android.app.Activity
import android.content.Context
import android.content.Intent
import android.media.projection.MediaProjectionManager
import android.os.Build
import android.os.Handler
import android.os.Looper
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

/**
 * MainActivity.kt — System Channel & MediaProjection Initiator for TrueFrame-X.
 *
 * Fully compliant with Android 14 (API 34)+:
 *   - Requests projection permission from the user
 *   - Delegates capture to ScreenCaptureService (Foreground Service with
 *     FOREGROUND_SERVICE_TYPE_MEDIA_PROJECTION)
 *   - Prevents SecurityException and IllegalStateException crashes on Android 14+
 */
class MainActivity : FlutterActivity() {

    companion object {
        private const val CHANNEL = "com.trueframe/screen_capture"
        private const val MEDIA_PROJECTION_REQUEST = 100
    }

    private var methodResult: MethodChannel.Result? = null
    private var mediaProjectionManager: MediaProjectionManager? = null

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)

        mediaProjectionManager = getSystemService(
            Context.MEDIA_PROJECTION_SERVICE
        ) as MediaProjectionManager

        MethodChannel(
            flutterEngine.dartExecutor.binaryMessenger,
            CHANNEL
        ).setMethodCallHandler { call, result ->
            when (call.method) {
                "startCapture" -> startScreenCapture(result)
                "captureFrame" -> {
                    val bytes = ScreenCaptureService.captureFrame()
                    result.success(bytes)
                }
                "stopCapture" -> {
                    stopScreenCapture()
                    result.success(true)
                }
                "checkPermission" -> {
                    result.success(ScreenCaptureService.isCapturing())
                }
                "updateNotification" -> {
                    val title = call.argument<String>("title") ?: "🟢 TrueFrame-X Active Guard"
                    val content = call.argument<String>("content") ?: "Screen monitoring active"
                    ScreenCaptureService.updateNotificationText(this, title, content)
                    result.success(true)
                }
                "showThreatNotification" -> {
                    val title = call.argument<String>("title") ?: "⚠️ AI Deepfake Detected!"
                    val content = call.argument<String>("content") ?: "Synthetic facial manipulation identified on screen"
                    val appName = call.argument<String>("appName")
                    ScreenCaptureService.showThreatNotification(this, title, content, appName)
                    result.success(true)
                }
                else -> result.notImplemented()
            }
        }
    }

    // ── Start MediaProjection Permission Flow ───────────────────────────────

    private fun startScreenCapture(result: MethodChannel.Result) {
        if (ScreenCaptureService.isCapturing()) {
            result.success(true)
            return
        }
        methodResult = result
        try {
            val captureIntent = mediaProjectionManager!!.createScreenCaptureIntent()
            startActivityForResult(captureIntent, MEDIA_PROJECTION_REQUEST)
        } catch (e: Exception) {
            result.error("PROJECTION_INTENT_ERROR", e.message, null)
            methodResult = null
        }
    }

    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)

        if (requestCode == MEDIA_PROJECTION_REQUEST) {
            if (resultCode == Activity.RESULT_OK && data != null) {
                val serviceIntent = Intent(this, ScreenCaptureService::class.java).apply {
                    action = ScreenCaptureService.ACTION_START
                    putExtra(ScreenCaptureService.EXTRA_RESULT_CODE, resultCode)
                    putExtra(ScreenCaptureService.EXTRA_RESULT_DATA, data)
                }

                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                    startForegroundService(serviceIntent)
                } else {
                    startService(serviceIntent)
                }

                // Give the foreground service a brief moment to initialize the virtual display
                Handler(Looper.getMainLooper()).postDelayed({
                    methodResult?.success(true)
                    methodResult = null
                }, 400)
            } else {
                methodResult?.error(
                    "PERMISSION_DENIED",
                    "Screen capture permission denied by user",
                    null
                )
                methodResult = null
            }
        }
    }

    // ── Stop Capture ────────────────────────────────────────────────────────

    private fun stopScreenCapture() {
        val stopIntent = Intent(this, ScreenCaptureService::class.java).apply {
            action = ScreenCaptureService.ACTION_STOP
        }
        startService(stopIntent)
    }

    override fun onDestroy() {
        super.onDestroy()
    }
}
