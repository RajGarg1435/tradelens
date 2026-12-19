package com.rajgarg.tradelens.data.local

import androidx.datastore.preferences.core.PreferenceDataStoreFactory
import java.io.File
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

class TokenStoreTest {

    @get:Rule
    val tempFolder = TemporaryFolder()

    private fun withStore(block: suspend (TokenStore) -> Unit) {
        val scope = CoroutineScope(Dispatchers.IO + SupervisorJob())
        try {
            val dataStore = PreferenceDataStoreFactory.create(scope = scope) {
                File(tempFolder.root, "auth.preferences_pb")
            }
            runBlocking { block(TokenStore(dataStore)) }
        } finally {
            scope.cancel()
        }
    }

    @Test
    fun savedTokenIsReadBackWithItsExpiry() = withStore { store ->
        store.save(token = "abc", expiresInMinutes = 60, nowMillis = 1_000L)

        val stored = store.token.first()

        assertEquals("abc", stored?.value)
        assertEquals(1_000L + 60 * 60_000L, stored?.expiresAtMillis)
    }

    @Test
    fun clearRemovesTheToken() = withStore { store ->
        store.save(token = "abc", expiresInMinutes = 60, nowMillis = 1_000L)

        store.clear()

        assertNull(store.token.first())
    }

    @Test
    fun tokenIsValidOnlyBeforeItExpires() {
        val token = StoredToken(value = "abc", expiresAtMillis = 5_000L)

        assertTrue(token.isValid(nowMillis = 4_999L))
        assertFalse(token.isValid(nowMillis = 5_000L))
    }
}