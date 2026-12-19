package com.rajgarg.tradelens.ui.login

import com.rajgarg.tradelens.data.repository.AuthRepository
import com.rajgarg.tradelens.data.repository.LoginResult
import io.mockk.coEvery
import io.mockk.coVerify
import io.mockk.mockk
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.UnconfinedTestDispatcher
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.setMain
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test

@OptIn(ExperimentalCoroutinesApi::class)
class LoginViewModelTest {

    private val authRepository = mockk<AuthRepository>()

    @Before
    fun setUp() {
        Dispatchers.setMain(UnconfinedTestDispatcher())
    }

    @After
    fun tearDown() {
        Dispatchers.resetMain()
    }

    private fun viewModelWith(username: String, password: String): LoginViewModel {
        val viewModel = LoginViewModel(authRepository)
        viewModel.onUsernameChange(username)
        viewModel.onPasswordChange(password)
        return viewModel
    }

    @Test
    fun blankFieldsShowAMessageAndSkipTheBackend() {
        val viewModel = viewModelWith(username = "", password = "")

        viewModel.onLoginClick()

        assertEquals("Enter your username and password.", viewModel.uiState.value.errorMessage)
        coVerify(exactly = 0) { authRepository.login(any(), any()) }
    }

    @Test
    fun successfulLoginMarksLoggedInAndClearsThePassword() {
        coEvery { authRepository.login("user", "pass") } returns LoginResult.Success
        val viewModel = viewModelWith("user", "pass")

        viewModel.onLoginClick()

        val state = viewModel.uiState.value
        assertTrue(state.isLoggedIn)
        assertFalse(state.isLoading)
        assertNull(state.errorMessage)
        assertEquals("", state.password)
    }

    @Test
    fun wrongCredentialsShowAnErrorAndKeepTheUserOnTheScreen() {
        coEvery { authRepository.login("user", "wrong") } returns LoginResult.InvalidCredentials
        val viewModel = viewModelWith("user", "wrong")

        viewModel.onLoginClick()

        val state = viewModel.uiState.value
        assertEquals("Incorrect username or password.", state.errorMessage)
        assertFalse(state.isLoggedIn)
        assertFalse(state.isLoading)
    }

    @Test
    fun lockoutMessageContainsTheWaitTime() {
        coEvery { authRepository.login("user", "pass") } returns LoginResult.Locked(30)
        val viewModel = viewModelWith("user", "pass")

        viewModel.onLoginClick()

        assertEquals(
            "Too many failed attempts. Try again in 30 seconds.",
            viewModel.uiState.value.errorMessage
        )
    }

    @Test
    fun networkErrorExplainsHowToFixIt() {
        coEvery { authRepository.login("user", "pass") } returns LoginResult.NetworkError
        val viewModel = viewModelWith("user", "pass")

        viewModel.onLoginClick()

        val message = viewModel.uiState.value.errorMessage.orEmpty()
        assertTrue(message.startsWith("Cannot reach the backend."))
    }

    @Test
    fun serverErrorShowsAGenericMessage() {
        coEvery { authRepository.login("user", "pass") } returns LoginResult.ServerError
        val viewModel = viewModelWith("user", "pass")

        viewModel.onLoginClick()

        assertEquals(
            "The server returned an error. Please try again.",
            viewModel.uiState.value.errorMessage
        )
    }

    @Test
    fun editingAFieldClearsTheError() {
        coEvery { authRepository.login("user", "wrong") } returns LoginResult.InvalidCredentials
        val viewModel = viewModelWith("user", "wrong")
        viewModel.onLoginClick()

        viewModel.onPasswordChange("wrong2")

        assertNull(viewModel.uiState.value.errorMessage)
    }

    @Test
    fun usernameIsTrimmedBeforeLogin() {
        coEvery { authRepository.login("user", "pass") } returns LoginResult.Success
        val viewModel = viewModelWith("  user  ", "pass")

        viewModel.onLoginClick()

        coVerify(exactly = 1) { authRepository.login("user", "pass") }
    }

    @Test
    fun handlingALoginResetsTheLoggedInFlag() {
        coEvery { authRepository.login("user", "pass") } returns LoginResult.Success
        val viewModel = viewModelWith("user", "pass")
        viewModel.onLoginClick()

        viewModel.onLoginHandled()

        assertFalse(viewModel.uiState.value.isLoggedIn)
    }
}