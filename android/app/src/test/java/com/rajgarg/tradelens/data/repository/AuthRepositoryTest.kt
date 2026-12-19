package com.rajgarg.tradelens.data.repository

import androidx.datastore.preferences.core.PreferenceDataStoreFactory
import com.rajgarg.tradelens.data.local.TokenStore
import com.rajgarg.tradelens.data.remote.HealthResponse
import com.rajgarg.tradelens.data.remote.LoginRequest
import com.rajgarg.tradelens.data.remote.TokenResponse
import com.rajgarg.tradelens.data.remote.TradeLensApi
import java.io.File
import java.io.IOException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.runBlocking
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.Protocol
import okhttp3.Request
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import retrofit2.HttpException
import retrofit2.Response

class AuthRepositoryTest {

    @get:Rule
    val tempFolder = TemporaryFolder()

    /** A stand-in for the backend: login does whatever the test tells it to. */
    private class FakeApi(private val onLogin: () -> TokenResponse) : TradeLensApi {
        override suspend fun health(): HealthResponse = HealthResponse("ok")
        override suspend fun login(request: LoginRequest): TokenResponse = onLogin()
    }

    private fun httpError(code: Int, retryAfter: String? = null): HttpException {
        val body = "{}".toResponseBody("application/json".toMediaType())
        val raw = okhttp3.Response.Builder()
            .code(code)
            .message("error")
            .protocol(Protocol.HTTP_1_1)
            .request(Request.Builder().url("http://localhost/").build())
            .apply { if (retryAfter != null) header("Retry-After", retryAfter) }
            .build()
        return HttpException(Response.error<TokenResponse>(body, raw))
    }

    private fun withRepository(
        api: TradeLensApi,
        block: suspend (AuthRepository, TokenStore) -> Unit
    ) {
        val scope = CoroutineScope(Dispatchers.IO + SupervisorJob())
        try {
            val dataStore = PreferenceDataStoreFactory.create(scope = scope) {
                File(tempFolder.root, "auth.preferences_pb")
            }
            val store = TokenStore(dataStore)
            runBlocking { block(AuthRepository(api, store), store) }
        } finally {
            scope.cancel()
        }
    }

    private val validToken = TokenResponse("secret-token", "bearer", 60)

    @Test
    fun successfulLoginSavesTheToken() = withRepository(FakeApi { validToken }) { repo, store ->
        val result = repo.login("user", "pass")

        assertEquals(LoginResult.Success, result)
        assertEquals("secret-token", store.token.first()?.value)
    }

    @Test
    fun wrongCredentialsAreReportedAndNothingIsSaved() =
        withRepository(FakeApi { throw httpError(401) }) { repo, store ->
            val result = repo.login("user", "wrong")

            assertEquals(LoginResult.InvalidCredentials, result)
            assertNull(store.token.first())
        }

    @Test
    fun lockoutReportsTheRetryAfterSeconds() =
        withRepository(FakeApi { throw httpError(429, retryAfter = "30") }) { repo, _ ->
            assertEquals(LoginResult.Locked(30), repo.login("user", "pass"))
        }

    @Test
    fun otherHttpErrorsAreServerErrors() =
        withRepository(FakeApi { throw httpError(500) }) { repo, _ ->
            assertEquals(LoginResult.ServerError, repo.login("user", "pass"))
        }

    @Test
    fun unreachableBackendIsANetworkError() =
        withRepository(FakeApi { throw IOException("offline") }) { repo, _ ->
            assertEquals(LoginResult.NetworkError, repo.login("user", "pass"))
        }

    @Test
    fun hasValidTokenIsFalseWhenNothingIsSaved() =
        withRepository(FakeApi { validToken }) { repo, _ ->
            assertFalse(repo.hasValidToken())
        }

    @Test
    fun hasValidTokenIsTrueAfterLoginAndFalseAfterExpiry() =
        withRepository(FakeApi { validToken }) { repo, store ->
            store.save(token = "abc", expiresInMinutes = 1, nowMillis = 0L)

            assertTrue(repo.hasValidToken(nowMillis = 59_999L))
            assertFalse(repo.hasValidToken(nowMillis = 60_000L))
        }

    @Test
    fun logoutRemovesTheToken() = withRepository(FakeApi { validToken }) { repo, store ->
        repo.login("user", "pass")

        repo.logout()

        assertNull(store.token.first())
    }
}