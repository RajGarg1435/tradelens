package com.rajgarg.tradelens.data.local

import androidx.datastore.core.DataStore
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.emptyPreferences
import androidx.datastore.preferences.core.longPreferencesKey
import androidx.datastore.preferences.core.stringPreferencesKey
import java.io.IOException
import javax.inject.Inject
import javax.inject.Singleton
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.catch
import kotlinx.coroutines.flow.map

/** A saved login token and the moment it stops being valid. */
data class StoredToken(
    val value: String,
    val expiresAtMillis: Long
) {
    fun isValid(nowMillis: Long): Boolean = expiresAtMillis > nowMillis

    // Keeps the token out of logs if this object is ever printed.
    override fun toString(): String = "StoredToken(expiresAtMillis=$expiresAtMillis, value=***)"
}

/** Saves the login token on the device so the password is not needed on every launch. */
@Singleton
class TokenStore @Inject constructor(
    private val dataStore: DataStore<Preferences>
) {
    val token: Flow<StoredToken?> = dataStore.data
        .catch { error ->
            if (error is IOException) emit(emptyPreferences()) else throw error
        }
        .map { preferences ->
            val value = preferences[TOKEN_KEY]
            val expiresAt = preferences[EXPIRES_AT_KEY]
            if (value != null && expiresAt != null) StoredToken(value, expiresAt) else null
        }

    suspend fun save(
        token: String,
        expiresInMinutes: Int,
        nowMillis: Long = System.currentTimeMillis()
    ) {
        dataStore.edit { preferences ->
            preferences[TOKEN_KEY] = token
            preferences[EXPIRES_AT_KEY] = nowMillis + expiresInMinutes * 60_000L
        }
    }

    suspend fun clear() {
        dataStore.edit { it.clear() }
    }

    private companion object {
        val TOKEN_KEY = stringPreferencesKey("access_token")
        val EXPIRES_AT_KEY = longPreferencesKey("expires_at_millis")
    }
}