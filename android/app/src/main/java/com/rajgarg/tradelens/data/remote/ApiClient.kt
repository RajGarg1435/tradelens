package com.rajgarg.tradelens.data.remote

import java.util.concurrent.TimeUnit
import kotlinx.serialization.json.Json
import okhttp3.Interceptor
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.logging.HttpLoggingInterceptor
import retrofit2.Retrofit
import retrofit2.converter.kotlinx.serialization.asConverterFactory

object ApiClient {

    // The laptop's address on the local network. A Settings screen will replace this later.
    const val DEFAULT_BASE_URL = "http://192.168.1.80:8000/"

    private val json = Json { ignoreUnknownKeys = true }

    fun create(
        baseUrl: String = DEFAULT_BASE_URL,
        authInterceptor: Interceptor? = null
    ): TradeLensApi {
        // BASIC logs only the request line, never headers or bodies, so tokens stay out of the log.
        val logging = HttpLoggingInterceptor().apply {
            level = HttpLoggingInterceptor.Level.BASIC
        }
        val client = OkHttpClient.Builder()
            .apply { authInterceptor?.let { addInterceptor(it) } }
            .addInterceptor(logging)
            .connectTimeout(10, TimeUnit.SECONDS)
            .readTimeout(30, TimeUnit.SECONDS)
            .build()

        return Retrofit.Builder()
            .baseUrl(baseUrl)
            .client(client)
            .addConverterFactory(json.asConverterFactory("application/json".toMediaType()))
            .build()
            .create(TradeLensApi::class.java)
    }
}