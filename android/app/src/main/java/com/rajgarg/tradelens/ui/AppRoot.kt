package com.rajgarg.tradelens.ui

import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.hilt.lifecycle.viewmodel.compose.hiltViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.rajgarg.tradelens.ui.health.HealthScreen
import com.rajgarg.tradelens.ui.login.LoginScreen

/** Shows the login screen or the app, depending on whether a valid token is saved. */
@Composable
fun AppRoot(
    modifier: Modifier = Modifier,
    viewModel: AppViewModel = hiltViewModel()
) {
    val session by viewModel.sessionState.collectAsStateWithLifecycle()

    when (session) {
        SessionState.Checking -> Box(
            modifier = modifier.fillMaxSize(),
            contentAlignment = Alignment.Center
        ) {
            CircularProgressIndicator()
        }

        SessionState.LoggedOut -> LoginScreen(
            onLoggedIn = viewModel::onLoggedIn,
            modifier = modifier
        )

        // The health screen is a temporary home until the real screens exist.
        SessionState.LoggedIn -> Box(modifier = modifier.fillMaxSize()) {
            HealthScreen(modifier = Modifier.fillMaxSize())
            TextButton(
                onClick = viewModel::onLogout,
                modifier = Modifier
                    .align(Alignment.BottomCenter)
                    .padding(16.dp)
            ) {
                Text("Log out")
            }
        }
    }
}