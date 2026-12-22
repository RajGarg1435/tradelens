package com.rajgarg.tradelens.di

import com.rajgarg.tradelens.data.remote.ApiClient
import com.rajgarg.tradelens.data.remote.AuthInterceptor
import com.rajgarg.tradelens.data.remote.TradeLensApi
import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.components.SingletonComponent
import javax.inject.Singleton

@Module
@InstallIn(SingletonComponent::class)
object NetworkModule {

    @Provides
    @Singleton
    fun provideTradeLensApi(authInterceptor: AuthInterceptor): TradeLensApi =
        ApiClient.create(authInterceptor = authInterceptor)
}