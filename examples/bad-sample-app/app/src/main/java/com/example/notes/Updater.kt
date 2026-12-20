package com.example.notes

import android.content.Context
import android.content.Intent
import android.net.Uri

object Updater {
    const val URL = "http://updates.example.com/notes-latest.apk"
    fun install(ctx: Context, file: Uri) {
        val i = Intent(Intent.ACTION_VIEW).setDataAndType(file, "application/vnd.android.package-archive")
        ctx.startActivity(i)
    }
}
