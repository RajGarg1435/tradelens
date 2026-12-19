package com.rajgarg.tradelens.data.repository

import com.rajgarg.tradelens.data.local.TokenStore
import com.rajgarg.tradelens.data.remote.LoginRequest
import com.rajgarg.tradelens.data.remote.TradeLensApi
import java.io.IOException
import javax.inject.Inject
import javax.inject.Singleton
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.flow.first
import retrofit2.HttpException

/** Every way a login attempt can end. */
sealed interface LoginResult {
    data object Success : LoginResult
    data object InvalidCredentials : LoginResult
    data class Locked(val retryAfterSeconds: Int?) : LoginResult
    data object NetworkError : LoginResult
    data object ServerError : LoginResult
}

/** Logs in against the backend and keeps the resulting token on the device. */
@Singleton
class AuthRepository @Inject constructor(
    private val api: TradeLensApi,
    private val tokenStore: TokenStore
) {

    suspend fun login(username: String, password: String): LoginResult =
        try {
            val response = api.login(LoginRequest(username, password))
            tokenStore.save(response.accessToken, response.expiresInMinutes)
            LoginResult.Success
        } catch (e: CancellationException) {
            throw e
        } catch (e: HttpException) {
            when (e.code()) {
                401 -> LoginResult.InvalidCredentials
                429 -> LoginResult.Locked(
                    e.response()?.headers()?.get("Retry-After")?.toIntOrNull()
                )
                else -> LoginResult.ServerError
            }
        } catch (e: IOException) {
            LoginResult.NetworkError
        }

    suspend fun logout() {
        tokenStore.clear()
    }

    suspend fun hasValidToken(nowMillis: Long = System.currentTimeMillis()): Boolean =
        tokenStore.token.first()?.isValid(nowMillis) == true
}