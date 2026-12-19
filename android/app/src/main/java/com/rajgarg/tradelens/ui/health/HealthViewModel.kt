package com.rajgarg.tradelens.ui.health

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.rajgarg.tradelens.data.remote.ApiClient
import com.rajgarg.tradelens.data.remote.TradeLensApi
import java.io.IOException
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import retrofit2.HttpException

sealed interface HealthUiState {
    data object Loading : HealthUiState
    data class Success(val status: String) : HealthUiState
    data class Error(val message: String) : HealthUiState
}

// The API is created here by default; dependency injection (Hilt) will replace this later.
class HealthViewModel(
    private val api: TradeLensApi = ApiClient.create()
) : ViewModel() {

    private val _uiState = MutableStateFlow<HealthUiState>(HealthUiState.Loading)
    val uiState: StateFlow<HealthUiState> = _uiState.asStateFlow()

    init {
        checkHealth()
    }

    fun checkHealth() {
        _uiState.value = HealthUiState.Loading
        viewModelScope.launch {
            _uiState.value = try {
                HealthUiState.Success(api.health().status)
            } catch (e: CancellationException) {
                throw e
            } catch (e: IOException) {
                HealthUiState.Error(
                    "Cannot reach the backend. Check that the server is running " +
                            "and the phone is on the same Wi-Fi as the laptop."
                )
            } catch (e: HttpException) {
                HealthUiState.Error("The backend returned an error (HTTP ${e.code()}).")
            }
        }
    }
}