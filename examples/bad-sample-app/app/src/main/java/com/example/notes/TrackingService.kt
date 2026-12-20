package com.example.notes

import android.app.Service
import android.content.Intent
import com.google.android.gms.location.GeofencingClient

class TrackingService : Service() {
    lateinit var geofencingClient: GeofencingClient
    override fun onBind(intent: Intent?) = null
}
