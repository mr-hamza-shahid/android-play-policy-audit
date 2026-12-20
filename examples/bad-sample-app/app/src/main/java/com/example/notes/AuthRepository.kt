package com.example.notes

import com.google.firebase.auth.FirebaseAuth

class AuthRepository(private val auth: FirebaseAuth = FirebaseAuth.getInstance()) {
    fun signUp(email: String, password: String) =
        auth.createUserWithEmailAndPassword(email, password)
}
