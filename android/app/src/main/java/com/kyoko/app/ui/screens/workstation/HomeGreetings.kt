package com.kyoko.app.ui.screens.workstation

import java.util.Calendar

object HomeGreetings {
    private val EarlyMorning = listOf(
        "Early start today",
        "Quiet hours, fast downloads",
        "Good morning, early bird",
        "The world is still waking up",
        "Fresh morning, calm queue",
        "Up before the crowd",
        "A quiet start to the day",
        "Sunrise and steady speeds",
        "Early light, clear mind",
        "Peaceful morning to you",
        "Starting ahead of schedule",
        "Calm waters this morning",
        "First light, ready when you are",
        "Still and quiet this morning",
        "Soft start to a new day",
    )

    private val Morning = listOf(
        "Good morning",
        "Hope your morning feels calm",
        "Ready for a smooth morning",
        "Morning, what's on the queue?",
        "A fresh day starts here",
        "Wishing you a clear morning",
        "Coffee and clean transfers",
        "Good morning — all quiet here",
        "Light and steady this morning",
        "Here whenever you need a file",
        "Bright morning ahead",
        "Easy morning, zero clutter",
        "Starting fresh this morning",
        "Morning check-in: all clear",
        "Take the morning at your pace",
        "Everything is ready this morning",
        "Simple, fast, and ready",
        "Good morning, wide open queue",
    )

    private val Afternoon = listOf(
        "Good afternoon",
        "Midday calm, ready to go",
        "Hope the day is treating you well",
        "Afternoon — queue is clear",
        "Taking things smoothly today",
        "A quiet pause in the afternoon",
        "Halfway through the day",
        "Good afternoon, all set here",
        "Keep it light this afternoon",
        "Nothing urgent waiting",
        "Clear space for whatever's next",
        "Smooth sailing this afternoon",
        "Ready when you are",
        "Clean desk, empty queue",
        "An easy afternoon ahead",
        "Everything running quietly",
        "Good afternoon — calm and ready",
        "Just the essentials today",
    )

    private val Evening = listOf(
        "Good evening",
        "Winding down smoothly",
        "Hope today went well",
        "Calm evening ahead",
        "Evening — ready when you are",
        "Time to relax a little",
        "Quiet evening, clear queue",
        "Settling in for the night",
        "Easy evening transfers",
        "All clear this evening",
        "Soft light, steady speeds",
        "Enjoy the slower pace",
        "Good evening — take it easy",
        "A peaceful end to the day",
        "Queue is open for tonight",
        "Nothing waiting on you",
        "Unwind — we'll handle the rest",
        "Evening calm, zero noise",
    )

    private val LateNight = listOf(
        "Still up? Queue is quiet",
        "Late-night bandwidth feels nice",
        "Calm night, clear mind",
        "Night owl hours",
        "Quiet night, wide open speeds",
        "Low lights, clean workspace",
        "Ready for the night shift",
        "Soft silence after midnight",
        "Take care, don't stay up too late",
        "Late hours, steady pace",
        "Everything sleeps, we stay ready",
        "Peaceful night out there",
        "After-hours calm",
        "Quietly waiting in the dark",
        "Still here whenever you need",
        "Midnight clarity",
    )

    private val Monday = listOf(
        "Fresh week, clean slate",
        "Here's to an easy Monday",
        "New week, calm queue",
        "Ease into the week",
        "Monday morning, wide open",
    )

    private val Friday = listOf(
        "Happy Friday — almost there",
        "Friday calm feels good",
        "Winding down the week",
        "Weekend is around the corner",
        "Smooth finish to the week",
    )

    private val Weekend = listOf(
        "Easy weekend ahead",
        "Slow down, it's the weekend",
        "Weekend mode: calm and clear",
        "No rush today",
        "Hope you get some rest today",
        "Unplugged, unhurried, ready",
        "Cozy weekend vibes",
        "Plenty of time today",
    )

    val AllGreetingsCount: Int =
        EarlyMorning.size + Morning.size + Afternoon.size + Evening.size + LateNight.size +
            Monday.size + Friday.size + Weekend.size

    fun pickGreeting(calendar: Calendar = Calendar.getInstance()): String {
        val hour = calendar.get(Calendar.HOUR_OF_DAY)
        val dow = calendar.get(Calendar.DAY_OF_WEEK)
        val dayOfYear = calendar.get(Calendar.DAY_OF_YEAR)

        val base = when (hour) {
            in 4..6 -> EarlyMorning
            in 7..11 -> Morning
            in 12..16 -> Afternoon
            in 17..21 -> Evening
            else -> LateNight
        }
        val dayExtra = when (dow) {
            Calendar.MONDAY -> Monday
            Calendar.FRIDAY -> Friday
            Calendar.SATURDAY, Calendar.SUNDAY -> Weekend
            else -> emptyList()
        }
        val pool = base + dayExtra
        val idx = ((dayOfYear * 31) + hour) % pool.size
        return pool[idx.coerceAtLeast(0)]
    }
}
