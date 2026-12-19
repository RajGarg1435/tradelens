package com.rajgarg.tradelens.data.remote

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

/** Credentials sent to POST /auth/login. */
@Serializable
data class LoginRequest(
    val username: String,
    val password: String
) {
    // Keeps the password out of logs if this object is ever printed.
    override fun toString(): String = "LoginRequest(username=$username, password=***)"
}

/** The token returned by POST /auth/login. */
@Serializable
data class TokenResponse(
    @SerialName("access_token") val accessToken: String,
    @SerialName("token_type") val tokenType: String = "bearer",
    @SerialName("expires_in_minutes") val expiresInMinutes: Int
) {
    // Keeps the token out of logs if this object is ever printed.
    override fun toString(): String =
        "TokenResponse(tokenType=$tokenType, expiresInMinutes=$expiresInMinutes, accessToken=***)"
}