package com.kyoko.app.util

import kotlin.math.abs
import kotlin.math.sign

/** Pure maths behind the speed graph. */
object ChartMath {
    /** Light three-point smoothing, so one noisy second does not turn into a needle. */
    fun smooth(values: List<Long>): FloatArray = FloatArray(values.size) { i ->
        val prev = values[(i - 1).coerceAtLeast(0)]
        val next = values[(i + 1).coerceAtMost(values.lastIndex)]
        (prev + 2f * values[i] + next) / 4f
    }

    /**
     * Slopes for a monotone cubic curve (Fritsch-Carlson, unit x spacing). Unlike a plain spline
     * it never overshoots, so the line cannot dip below zero or invent peaks.
     */
    fun monotoneSlopes(y: FloatArray): FloatArray {
        val n = y.size
        val m = FloatArray(n)
        if (n < 2) return m
        for (i in 1 until n - 1) {
            val a = y[i] - y[i - 1]
            val b = y[i + 1] - y[i]
            m[i] = if (a * b <= 0f) 0f else sign(a) * minOf(abs((a + b) / 2f), 2f * abs(a), 2f * abs(b))
        }
        m[0] = y[1] - y[0]
        m[n - 1] = y[n - 1] - y[n - 2]
        return m
    }
}
