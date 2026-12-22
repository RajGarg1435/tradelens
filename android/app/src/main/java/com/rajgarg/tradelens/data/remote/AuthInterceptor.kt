package com.rajgarg.tradelens.data.remote

import com.rajgarg.tradelens.data.local.TokenStore
import javax.inject.Inject
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.runBlocking
import okhttp3.Interceptor
import okhttp3.Response

/** Adds the saved login token to every request except the login call itself. */
class AuthInterceptor @Inject constructor(
    private val tokenStore: TokenStore
) : Interceptor {

    override fun intercept(chain: Interceptor.Chain): Response {
        val request = chain.request()
        if (request.url.encodedPath.endsWith("auth/login")) {
            return chain.proceed(request)
        }

        // OkHttp calls interceptors on a background thread, so blocking here is safe.
        val token = runBlocking { tokenStore.token.first() }
        val authorized = if (token != null && token.isValid(System.currentTimeMillis())) {
            request.newBuilder()
                .header("Authorization", "Bearer ${token.value}")
                .build()
        } else {
            request
        }
        return chain.proceed(authorized)
    }
}