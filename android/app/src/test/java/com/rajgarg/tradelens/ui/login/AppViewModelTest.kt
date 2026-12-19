package com.rajgarg.tradelens.ui.login

import com.rajgarg.tradelens.data.repository.AuthRepository
import io.mockk.Runs
import io.mockk.coEvery
import io.mockk.coVerify
import io.mockk.just
import io.mockk.mockk
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.UnconfinedTestDispatcher
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.setMain
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Before
import org.junit.Test
import com.rajgarg.tradelens.ui.AppViewModel
import com.rajgarg.tradelens.ui.SessionState

@OptIn(ExperimentalCoroutinesApi::class)
class AppViewModelTest {

    private val authRepository = mockk<AuthRepository>()

    @Before
    fun setUp() {
        Dispatchers.setMain(UnconfinedTestDispatcher())
    }

    @After
    fun tearDown() {
        Dispatchers.resetMain()
    }

    @Test
    fun savedValidTokenStartsLoggedIn() {
        coEvery { authRepository.hasValidToken(any()) } returns true

        val viewModel = AppViewModel(authRepository)

        assertEquals(SessionState.LoggedIn, viewModel.sessionState.value)
    }

    @Test
    fun missingOrExpiredTokenStartsLoggedOut() {
        coEvery { authRepository.hasValidToken(any()) } returns false

        val viewModel = AppViewModel(authRepository)

        assertEquals(SessionState.LoggedOut, viewModel.sessionState.value)
    }

    @Test
    fun successfulLoginMovesToLoggedIn() {
        coEvery { authRepository.hasValidToken(any()) } returns false
        val viewModel = AppViewModel(authRepository)

        viewModel.onLoggedIn()

        assertEquals(SessionState.LoggedIn, viewModel.sessionState.value)
    }

    @Test
    fun logoutClearsTheTokenAndMovesToLoggedOut() {
        coEvery { authRepository.hasValidToken(any()) } returns true
        coEvery { authRepository.logout() } just Runs
        val viewModel = AppViewModel(authRepository)

        viewModel.onLogout()

        assertEquals(SessionState.LoggedOut, viewModel.sessionState.value)
        coVerify(exactly = 1) { authRepository.logout() }
    }
}