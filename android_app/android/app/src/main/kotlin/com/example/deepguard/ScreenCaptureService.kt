package com.example.deepguard

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.graphics.Bitmap
import android.graphics.PixelFormat
import android.hardware.display.DisplayManager
import android.hardware.display.VirtualDisplay
import android.media.Image
import android.media.ImageReader
import android.media.projection.MediaProjection
import android.media.projection.MediaProjectionManager
import android.os.Build
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import androidx.core.app.NotificationCompat
import java.io.ByteArrayOutputStream

/**
 * ScreenCaptureService.kt — Native Foreground Service for Android 14+ MediaProjection.
 *
 * Requirements for Android 14 (API 34)+:
 *   1. Must call startForeground() with FOREGROUND_SERVICE_TYPE_MEDIA_PROJECTION
 *      BEFORE calling MediaProjectionManager.getMediaProjection().
 *   2. Must register a MediaProjection.Callback prior to calling createVirtualDisplay().
 *   3. Keeps the process in FOREGROUND_SERVICE state so the AI pipeline continues
 *      scanning while the user scrolls Instagram, YouTube, Reels, or TikTok.
 */
class ScreenCaptureService : Service() {

    companion object {
        const val ACTION_START = "com.example.deepguard.START_CAPTURE"
        const val ACTION_STOP = "com.example.deepguard.STOP_CAPTURE"
        const val EXTRA_RESULT_CODE = "extra_result_code"
        const val EXTRA_RESULT_DATA = "extra_result_data"

        private const val NOTIFICATION_ID = 9001
        private const val CHANNEL_ID = "trueframe_capture_channel"
        const val THREAT_NOTIFICATION_ID = 9002
        const val THREAT_CHANNEL_ID = "trueframe_threat_alert_channel"
        private const val MAX_CAPTURE_WIDTH = 1080
        private const val JPEG_QUALITY = 92

        @Volatile
        var instance: ScreenCaptureService? = null
            private set

        fun isCapturing(): Boolean = instance?.isReady == true

        fun captureFrame(): ByteArray? {
            return instance?.acquireFrameBytes()
        }

        fun updateNotificationText(context: Context, title: String, text: String) {
            val manager = context.getSystemService(Context.NOTIFICATION_SERVICE) as? NotificationManager
            val notification = instance?.buildNotification(title, text)
            if (notification != null && manager != null) {
                manager.notify(NOTIFICATION_ID, notification)
            }
        }

        fun showThreatNotification(context: Context, title: String, text: String, appName: String? = null) {
            val manager = context.getSystemService(Context.NOTIFICATION_SERVICE) as? NotificationManager ?: return

            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                val existing = manager.getNotificationChannel(THREAT_CHANNEL_ID)
                if (existing == null) {
                    val threatChannel = NotificationChannel(
                        THREAT_CHANNEL_ID,
                        "TrueFrame-X AI Threat Alerts",
                        NotificationManager.IMPORTANCE_HIGH
                    ).apply {
                        description = "Immediate pop-up alerts over active apps when AI deepfake media is detected"
                        enableVibration(true)
                        vibrationPattern = longArrayOf(0, 300, 150, 300)
                        lockscreenVisibility = Notification.VISIBILITY_PUBLIC
                        setShowBadge(true)
                    }
                    manager.createNotificationChannel(threatChannel)
                }
            }

            val launchIntent = context.packageManager.getLaunchIntentForPackage(context.packageName)?.apply {
                flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
                putExtra("threat_alert", true)
            }
            val pendingIntent = PendingIntent.getActivity(
                context, 101, launchIntent,
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
            )

            val fullScreenPendingIntent = PendingIntent.getActivity(
                context, 102, launchIntent,
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
            )

            val builder = NotificationCompat.Builder(context, THREAT_CHANNEL_ID)
                .setContentTitle(title)
                .setContentText(text)
                .setStyle(NotificationCompat.BigTextStyle().bigText("$text\nSource: ${appName ?: "Screen Media"}\nTap to inspect forensic Grad-CAM decomposition."))
                .setSmallIcon(R.mipmap.ic_launcher)
                .setPriority(NotificationCompat.PRIORITY_MAX)
                .setCategory(NotificationCompat.CATEGORY_ALARM)
                .setAutoCancel(true)
                .setVibrate(longArrayOf(0, 300, 150, 300))
                .setContentIntent(pendingIntent)
                .setFullScreenIntent(fullScreenPendingIntent, true)
                .setColor(0xFFF43F5E.toInt())
                .setDefaults(NotificationCompat.DEFAULT_ALL)

            manager.notify(THREAT_NOTIFICATION_ID, builder.build())
        }
    }

    private var mediaProjection: MediaProjection? = null
    private var virtualDisplay: VirtualDisplay? = null
    private var imageReader: ImageReader? = null
    var isReady = false
        private set

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        instance = this
        createNotificationChannel()
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent == null) return START_NOT_STICKY

        when (intent.action) {
            ACTION_START -> {
                val resultCode = intent.getIntExtra(EXTRA_RESULT_CODE, 0)
                val resultData = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                    intent.getParcelableExtra(EXTRA_RESULT_DATA, Intent::class.java)
                } else {
                    @Suppress("DEPRECATION")
                    intent.getParcelableExtra(EXTRA_RESULT_DATA)
                }

                if (resultCode != 0 && resultData != null) {
                    // 1. MUST startForeground BEFORE getMediaProjection on Android 14+
                    startForegroundWithNotification(
                        "🟢 TrueFrame-X Active Guard",
                        "Live screen forensics active · Guarding against deepfakes"
                    )
                    // 2. Initialize MediaProjection inside the foreground service
                    initMediaProjection(resultCode, resultData)
                }
            }
            ACTION_STOP -> {
                stopCapture()
                stopSelf()
            }
        }
        return START_NOT_STICKY
    }

    private fun buildNotification(title: String, content: String): Notification {
        val launchIntent = packageManager.getLaunchIntentForPackage(packageName)
        val pendingIntent = PendingIntent.getActivity(
            this, 0, launchIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )

        return NotificationCompat.Builder(this, CHANNEL_ID)
            .setContentTitle(title)
            .setContentText(content)
            .setSmallIcon(R.mipmap.ic_launcher)
            .setOngoing(true)
            .setContentIntent(pendingIntent)
            .setPriority(NotificationCompat.PRIORITY_LOW)
            .setCategory(NotificationCompat.CATEGORY_SERVICE)
            .build()
    }

    private fun startForegroundWithNotification(title: String, content: String) {
        val notification = buildNotification(title, content)

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            startForeground(
                NOTIFICATION_ID,
                notification,
                ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PROJECTION
            )
        } else {
            startForeground(NOTIFICATION_ID, notification)
        }
    }

    private fun createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val manager = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager

            val channel = NotificationChannel(
                CHANNEL_ID,
                "TrueFrame-X Screen Forensics",
                NotificationManager.IMPORTANCE_LOW
            ).apply {
                description = "Notifies when real-time screen capture and deepfake analysis is active"
                setShowBadge(false)
            }
            manager.createNotificationChannel(channel)

            val threatChannel = NotificationChannel(
                THREAT_CHANNEL_ID,
                "TrueFrame-X AI Threat Alerts",
                NotificationManager.IMPORTANCE_HIGH
            ).apply {
                description = "Immediate pop-up alerts over active apps when AI deepfake media is detected"
                enableVibration(true)
                vibrationPattern = longArrayOf(0, 300, 150, 300)
                lockscreenVisibility = Notification.VISIBILITY_PUBLIC
                setShowBadge(true)
            }
            manager.createNotificationChannel(threatChannel)
        }
    }

    private fun initMediaProjection(resultCode: Int, data: Intent) {
        val mpManager = getSystemService(Context.MEDIA_PROJECTION_SERVICE) as MediaProjectionManager
        mediaProjection = mpManager.getMediaProjection(resultCode, data)

        if (mediaProjection == null) {
            return
        }

        // REQUIRED in Android 14 prior to createVirtualDisplay
        mediaProjection!!.registerCallback(object : MediaProjection.Callback() {
            override fun onStop() {
                stopCapture()
            }
        }, Handler(Looper.getMainLooper()))

        setupVirtualDisplay()
        isReady = true
    }

    private fun setupVirtualDisplay() {
        val metrics = resources.displayMetrics
        val screenWidth = metrics.widthPixels
        val screenHeight = metrics.heightPixels
        val screenDensity = metrics.densityDpi

        // Proportional scale factor: maintain 1:1 pixel aspect ratio up to 1080p
        val scale = if (screenWidth > MAX_CAPTURE_WIDTH) {
            MAX_CAPTURE_WIDTH.toFloat() / screenWidth.toFloat()
        } else {
            1.0f
        }

        val captureWidth = (screenWidth * scale).toInt()
        val captureHeight = (screenHeight * scale).toInt()
        val captureDensity = (screenDensity * scale).toInt()

        imageReader = ImageReader.newInstance(
            captureWidth,
            captureHeight,
            PixelFormat.RGBA_8888,
            2
        )

        virtualDisplay = mediaProjection?.createVirtualDisplay(
            "TrueFrameScreenCapture",
            captureWidth,
            captureHeight,
            captureDensity,
            DisplayManager.VIRTUAL_DISPLAY_FLAG_AUTO_MIRROR,
            imageReader!!.surface,
            null,
            Handler(Looper.getMainLooper())
        )
    }

    fun acquireFrameBytes(): ByteArray? {
        val reader = imageReader ?: return null
        var image: Image? = null
        try {
            image = reader.acquireLatestImage()
            if (image == null) return null

            val planes = image.planes
            val buffer = planes[0].buffer
            val pixelStride = planes[0].pixelStride
            val rowStride = planes[0].rowStride
            val width = image.width
            val height = image.height

            val rowPadding = rowStride - pixelStride * width

            val rawBitmap = Bitmap.createBitmap(
                width + rowPadding / pixelStride,
                height,
                Bitmap.Config.ARGB_8888
            )
            rawBitmap.copyPixelsFromBuffer(buffer)

            val cleanBitmap = if (rowPadding > 0) {
                val cropped = Bitmap.createBitmap(rawBitmap, 0, 0, width, height)
                rawBitmap.recycle()
                cropped
            } else {
                rawBitmap
            }

            val outStream = ByteArrayOutputStream()
            cleanBitmap.compress(Bitmap.CompressFormat.JPEG, JPEG_QUALITY, outStream)
            cleanBitmap.recycle()

            return outStream.toByteArray()
        } catch (e: Exception) {
            return null
        } finally {
            image?.close()
        }
    }

    fun stopCapture() {
        isReady = false
        try {
            virtualDisplay?.release()
            virtualDisplay = null
            imageReader?.close()
            imageReader = null
            mediaProjection?.stop()
            mediaProjection = null
        } catch (_: Exception) {}

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.N) {
            stopForeground(STOP_FOREGROUND_REMOVE)
        } else {
            @Suppress("DEPRECATION")
            stopForeground(true)
        }
    }

    override fun onDestroy() {
        stopCapture()
        instance = null
        super.onDestroy()
    }
}
