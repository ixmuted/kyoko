package com.kyoko.app

import com.kyoko.app.util.FuzzySearch
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class FuzzySearchTest {
    @Test
    fun matchesMissingTrailingCharacter() {
        assertTrue(FuzzySearch.matches("Window", "Windo"))
        assertTrue(FuzzySearch.matches("Window", "Windo 11 Pro ISO"))
        assertTrue(FuzzySearch.matches("Windo", "Windows 11 Pro"))
    }

    @Test
    fun matchesAdjacentTranspositionAndSubstitution() {
        assertTrue(FuzzySearch.matches("Wnidow", "Windows 11"))
        assertTrue(FuzzySearch.matches("Ubutnu", "Ubuntu 24.04 LTS"))
        assertTrue(FuzzySearch.matches("Interstelar", "Interstellar.2014.1080p"))
    }

    @Test
    fun exactMatchesOutrankFuzzyMatches() {
        val exact = FuzzySearch.score("Window", "Window Manager")
        val fuzzy = FuzzySearch.score("Window", "Windo Manager")
        assertTrue("Expected exact ($exact) > fuzzy ($fuzzy)", exact > fuzzy)
    }

    @Test
    fun rejectsUnrelatedStrings() {
        assertFalse(FuzzySearch.matches("Window", "Arch Linux ISO"))
        assertEquals(0, FuzzySearch.score("Ubuntu", "Fedora Workstation"))
    }

    @Test
    fun handlesSeparatorAgnosticQueries() {
        assertTrue(FuzzySearch.matches("spiderman", "Spider-Man.2021.1080p"))
        assertTrue(FuzzySearch.matches("win11", "Win 11 Enterprise"))
    }
}
