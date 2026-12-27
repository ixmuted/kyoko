package com.kyoko.app.util

import java.text.Normalizer
import kotlin.math.abs
import kotlin.math.floor
import kotlin.math.max
import kotlin.math.min

/**
 * Typo-tolerant client-side fuzzy search engine.
 *
 * Combines accent/case normalization, exact & substring matching, separator-agnostic compact
 * matching, and Optimal String Alignment (Damerau-Levenshtein) edit distance with length-adaptive
 * typo budgets and prefix-window comparison (e.g. "Window" matches "Windo", "Wnidow" matches
 * "Window"). Exact and prefix matches always outrank fuzzy matches.
 */
object FuzzySearch {
    private val COMBINING_MARKS = Regex("\\p{Mn}+")
    private val SEP_REGEX = Regex("[\\s._\\-/\\\\:+()\\[\\]{},|]+")
    private val NON_ALNUM = Regex("[^a-z0-9]+")

    private fun normalize(raw: String): String {
        if (raw.isEmpty()) return ""
        val nfd = Normalizer.normalize(raw, Normalizer.Form.NFKD)
        return COMBINING_MARKS.replace(nfd, "").lowercase()
    }

    private fun maxTyposFor(len: Int): Int = when {
        len <= 2 -> 0
        len <= 4 -> 1
        len <= 8 -> 2
        else -> min(3, len / 3)
    }

    /** Bounded Optimal String Alignment (Damerau-Levenshtein) distance with early exit. */
    internal fun osaDistance(a: String, b: String, maxDist: Int): Int {
        val la = a.length
        val lb = b.length
        if (abs(la - lb) > maxDist) return maxDist + 1
        if (a == b) return 0
        if (la == 0) return lb
        if (lb == 0) return la

        var prev2: IntArray? = null
        var prev = IntArray(lb + 1) { it }
        for (i in 1..la) {
            val curr = IntArray(lb + 1)
            curr[0] = i
            val ai = a[i - 1]
            var rowMin = i
            for (j in 1..lb) {
                val cost = if (ai == b[j - 1]) 0 else 1
                var v = min(min(prev[j] + 1, curr[j - 1] + 1), prev[j - 1] + cost)
                if (i > 1 && j > 1 && ai == b[j - 2] && a[i - 2] == b[j - 1]) {
                    val tv = prev2!![j - 2] + 1
                    if (tv < v) v = tv
                }
                curr[j] = v
                if (v < rowMin) rowMin = v
            }
            if (rowMin > maxDist) return maxDist + 1
            prev2 = prev
            prev = curr
        }
        return prev[lb]
    }

    private fun bigramDice(a: String, b: String): Double {
        if (a.length < 2 || b.length < 2) return 0.0
        val counts = HashMap<String, Int>(a.length)
        for (i in 0 until a.length - 1) {
            val g = a.substring(i, i + 2)
            counts[g] = (counts[g] ?: 0) + 1
        }
        var inter = 0
        for (i in 0 until b.length - 1) {
            val g = b.substring(i, i + 2)
            val c = counts[g] ?: 0
            if (c > 0) {
                inter++
                counts[g] = c - 1
            }
        }
        return (2.0 * inter) / (a.length - 1 + b.length - 1)
    }

    private fun tokenScore(qt: String, targetTokens: List<String>, targetNorm: String): Int {
        if (qt.isEmpty()) return 100
        var best = 0
        for (tt in targetTokens) {
            if (tt == qt) return 100
            if (tt.startsWith(qt)) {
                best = max(best, 92)
                continue
            }
            if (tt.contains(qt)) {
                best = max(best, 84)
                continue
            }
            if (qt.length >= 3 && tt.length >= 3) {
                val budget = maxTyposFor(max(qt.length, min(tt.length, qt.length)))
                if (budget > 0) {
                    val d = osaDistance(qt, tt, budget)
                    if (d <= budget) {
                        best = max(best, max(45, 80 - d * 14))
                        continue
                    }
                    if (tt.length > qt.length) {
                        val pref = tt.substring(0, min(tt.length, qt.length + budget))
                        val dp = osaDistance(qt, pref, budget)
                        if (dp <= budget) {
                            best = max(best, max(42, 76 - dp * 14))
                            continue
                        }
                        val prefEq = tt.substring(0, qt.length)
                        val de = osaDistance(qt, prefEq, budget)
                        if (de <= budget) {
                            best = max(best, max(44, 78 - de * 14))
                            continue
                        }
                    }
                    if (qt.length >= 4 && tt.length >= 4) {
                        val dice = bigramDice(qt, tt)
                        if (dice >= 0.58) {
                            best = max(best, floor(35.0 + dice * 35.0).toInt())
                        }
                    }
                }
            }
        }
        if (best == 0 && targetNorm.contains(qt)) return 80
        return best
    }

    /** Returns 0 for no match, or a positive relevance score (higher = better match). */
    fun score(query: String, vararg fields: String): Int {
        val qNorm = normalize(query).trim()
        if (qNorm.isEmpty()) return 1000
        val combined = fields.filter { it.isNotBlank() }.joinToString(" ")
        val tNorm = normalize(combined)
        if (tNorm.isEmpty()) return 0
        if (qNorm == tNorm) return 1000

        val idx = tNorm.indexOf(qNorm)
        if (idx >= 0) {
            return if (idx == 0) 940 else max(860, 920 - min(idx, 60))
        }

        val qComp = NON_ALNUM.replace(qNorm, "")
        val tComp = NON_ALNUM.replace(tNorm, "")
        if (qComp.length >= 2 && tComp.contains(qComp)) return 840

        val qToks = SEP_REGEX.split(qNorm).filter { it.isNotEmpty() }
        if (qToks.isEmpty()) return 1000
        val tToks = SEP_REGEX.split(tNorm).filter { it.isNotEmpty() }

        var total = 0
        var matched = 0
        for (qt in qToks) {
            val sc = tokenScore(qt, tToks, tNorm)
            if (sc > 0) {
                matched++
                total += sc
            }
        }
        if (matched == qToks.size) {
            return max(100, ((total.toDouble() / qToks.size) * 7.5).toInt())
        }
        if (qToks.size >= 3 && matched >= qToks.size - 1 && (matched.toDouble() / qToks.size) >= 0.75) {
            return max(60, ((total.toDouble() / qToks.size) * 5.0).toInt())
        }

        if (qComp.length >= 3 && tComp.length >= 3) {
            val budget = maxTyposFor(qComp.length)
            if (budget > 0) {
                if (tComp.length <= qComp.length + budget) {
                    val d = osaDistance(qComp, tComp, budget)
                    if (d <= budget) return max(80, 420 - d * 90)
                } else {
                    val dp = osaDistance(qComp, tComp.substring(0, qComp.length), budget)
                    if (dp <= budget) return max(70, 380 - dp * 90)
                }
            }
        }
        return 0
    }

    fun matches(query: String, vararg fields: String): Boolean = score(query, *fields) > 0
}
