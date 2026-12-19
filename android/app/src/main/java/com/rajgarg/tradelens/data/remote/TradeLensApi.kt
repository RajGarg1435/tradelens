package com.rajgarg.tradelens.data.remote

import retrofit2.http.GET

interface TradeLensApi {

    @GET("health")
    suspend fun health(): HealthResponse
}