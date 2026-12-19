package com.rajgarg.tradelens.ui.login

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.rajgarg.tradelens.data.repository.AuthRepository
import com.rajgarg.tradelens.data.repository.LoginResult
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class LoginUiState(
    val username: String = "",
    val password: String = "",
    val isLoading: Boolean = false,
    val errorMessage: String? = null,
    val isLoggedIn: Boolean = false
) {
    // Keeps the password out of logs if this object is ever printed.
    override fun toString(): String =
        "LoginUiState(username=$username, password=***, isLoading=$isLoading, " +
                "errorMessage=$errorMessage, isLoggedIn=$isLoggedIn)"
}

@HiltViewModel
class LoginViewModel @Inject constructor(
    private val authRepository: AuthRepository
) : ViewModel() {

    private val _uiState = MutableStateFlow(LoginUiState())
    val uiState: StateFlow<LoginUiState> = _uiState.asStateFlow()

    fun onUsernameChange(value: String) {
        _uiState.update { it.copy(username = value, errorMessage = null) }
    }

    fun onPasswordChange(value: String) {
        _uiState.update { it.copy(password = value, errorMessage = null) }
    }


    /** Called once the screen has reacted to a successful login, so the flag does not linger. */
    fun onLoginHandled() {
        _uiState.update { it.copy(isLoggedIn = false) }
    }

    fun onLoginClick() {
        val current = _uiState.value
        if (current.isLoading) return

        if (current.username.isBlank() || current.password.isEmpty()) {
            _uiState.update { it.copy(errorMessage = "Enter your username and password.") }
            return
        }

        _uiState.update { it.copy(isLoading = true, errorMessage = null) }
        viewModelScope.launch {
            val result = authRepository.login(current.username.trim(), current.password)
            if (result is LoginResult.Success) {
                _uiState.update { it.copy(isLoading = false, password = "", isLoggedIn = true) }
            } else {
                _uiState.update { it.copy(isLoading = false, errorMessage = messageFor(result)) }
            }
        }
    }

    private fun messageFor(result: LoginResult): String? = when (result) {
        LoginResult.Success -> null
        LoginResult.InvalidCredentials -> "Incorrect username or password."
        is LoginResult.Locked -> {
            val seconds = result.retryAfterSeconds
            if (seconds != null) {
                "Too many failed attempts. Try again in $seconds seconds."
            } else {
                "Too many failed attempts. Try again later."
            }
        }
        LoginResult.NetworkError ->
            "Cannot reach the backend. Check that the server is running " +
                    "and the phone is on the same Wi-Fi as the laptop."
        LoginResult.ServerError -> "The server returned an error. Please try again."
    }
}