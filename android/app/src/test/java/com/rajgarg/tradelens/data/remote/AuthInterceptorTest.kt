package com.rajgarg.tradelens.data.remote

import androidx.datastore.preferences.core.PreferenceDataStoreFactory
import com.rajgarg.tradelens.data.local.TokenStore
import io.mockk.every
import io.mockk.mockk
import io.mockk.slot
import java.io.File
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.runBlocking
import okhttp3.Interceptor
import okhttp3.Protocol
import okhttp3.Request
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

class AuthInterceptorTest {

    @get:Rule
    val tempFolder = TemporaryFolder()

    private fun withInterceptor(block: suspend (AuthInterceptor, TokenStore) -> Unit) {
        val scope = CoroutineScope(Dispatchers.IO + SupervisorJob())
        try {
            val dataStore = PreferenceDataStoreFactory.create(scope = scope) {
                File(tempFolder.root, "auth.preferences_pb")
            }
            val store = TokenStore(dataStore)
            runBlocking { block(AuthInterceptor(store), store) }
        } finally {
            scope.cancel()
        }
    }

    /** Runs the interceptor on a request to [path] and returns what would reach the network. */
    private fun send(interceptor: AuthInterceptor, path: String): Request {
        val request = Request.Builder().url("http://localhost:8000$path").build()
        val sent = slot<Request>()
        val chain = mockk<Interceptor.Chain>()
        every { chain.request() } returns request
        every { chain.proceed(capture(sent)) } returns okhttp3.Response.Builder()
            .request(request)
            .protocol(Protocol.HTTP_1_1)
            .code(200)
            .message("OK")
            .build()

        interceptor.intercept(chain)

        return sent.captured
    }

    @Test
    fun validTokenIsSentAsABearerHeader() = withInterceptor { interceptor, store ->
        store.save(token = "abc", expiresInMinutes = 60)

        val sent = send(interceptor, "/search?q=gold")

        assertEquals("Bearer abc", sent.header("Authorization"))
    }

    @Test
    fun noHeaderIsAddedWhenNoTokenIsSaved() = withInterceptor { interceptor, _ ->
        assertNull(send(interceptor, "/search?q=gold").header("Authorization"))
    }

    @Test
    fun expiredTokenIsNotSent() = withInterceptor { interceptor, store ->
        store.save(token = "abc", expiresInMinutes = 1, nowMillis = 0L)

        assertNull(send(interceptor, "/search?q=gold").header("Authorization"))
    }

    @Test
    fun loginRequestNeverCarriesAToken() = withInterceptor { interceptor, store ->
        store.save(token = "abc", expiresInMinutes = 60)

        assertNull(send(interceptor, "/auth/login").header("Authorization"))
    }
}