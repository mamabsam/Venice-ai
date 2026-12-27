package com.mohammadsam.codswitcher

import android.Manifest
import android.annotation.SuppressLint
import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.webkit.*
import androidx.appcompat.app.AppCompatActivity
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat

class MainActivity : AppCompatActivity() {

    private val SITE = "https://YOUR-USER.github.io/YOUR-REPO/"

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(s: Bundle?) {
        super.onCreate(s)
        setContentView(R.layout.activity_main)

        if (Build.VERSION.SDK_INT >= 33 &&
            checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED)
            requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 1)

        if (Build.VERSION.SDK_INT >= 26) {
            val ch = NotificationChannel("sam", "SAM", NotificationManager.IMPORTANCE_HIGH)
            (getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager).createNotificationChannel(ch)
        }

        val wv = findViewById<WebView>(R.id.web)
        wv.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            databaseEnabled = true
            cacheMode = WebSettings.LOAD_DEFAULT
            loadWithOverviewMode = true
            useWideViewPort = true
            mediaPlaybackRequiresUserGesture = false
        }
        wv.addJavascriptInterface(Bridge(this), "Native")
        wv.webChromeClient = WebChromeClient()
        wv.webViewClient = object : WebViewClient() {
            override fun shouldOverrideUrlLoading(v: WebView, r: WebResourceRequest): Boolean {
                val u = r.url.toString()
                if (u.startsWith(SITE)) return false
                return try {
                    startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(u))); true
                } catch (e: Exception) { false }
            }
        }
        wv.loadUrl(SITE)
    }

    override fun onBackPressed() {
        val wv = findViewById<WebView>(R.id.web)
        if (wv.canGoBack()) wv.goBack() else super.onBackPressed()
    }

    class Bridge(private val ctx: Context) {
        @JavascriptInterface
        fun notify(t: String) {
            val n = NotificationCompat.Builder(ctx, "sam")
                .setSmallIcon(android.R.drawable.stat_notify_sync)
                .setContentTitle("محمد سام")
                .setContentText(t)
                .setPriority(NotificationCompat.PRIORITY_HIGH)
                .setAutoCancel(true)
                .build()
            try { NotificationManagerCompat.from(ctx).notify(1, n) } catch (_: SecurityException) {}
        }
    }
}
