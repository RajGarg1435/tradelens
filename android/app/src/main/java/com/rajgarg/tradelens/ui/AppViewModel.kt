package com.rajgarg.tradelens.ui

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.rajgarg.tradelens.data.repository.AuthRepository
import dagger.hilt.android.lifecycle.HiltViewModel
import javax.inject.Inject
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

/** Whether the user has to log in before using the app. */
sealed interface SessionState {
    data object Checking : SessionState
    data object LoggedIn : SessionState
    data object LoggedOut : SessionState
}

@HiltViewModel
class AppViewModel @Inject constructor(
    private val authRepository: AuthRepository
) : ViewModel() {

    private val _sessionState = MutableStateFlow<SessionState>(SessionState.Checking)
    val sessionState: StateFlow<SessionState> = _sessionState.asStateFlow()

    init {
        viewModelScope.launch {
            _sessionState.value = if (authRepository.hasValidToken()) {
                SessionState.LoggedIn
            } else {
                SessionState.LoggedOut
            }
        }
    }

    fun onLoggedIn() {
        _sessionState.value = SessionState.LoggedIn
    }

    fun onLogout() {
        viewModelScope.launch {
            authRepository.logout()
            _sessionState.value = SessionState.LoggedOut
        }
    }
}