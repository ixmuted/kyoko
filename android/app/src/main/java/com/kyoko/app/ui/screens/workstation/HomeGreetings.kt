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
        "Good morning, all quiet here",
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
        "Afternoon, queue is clear",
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
        "Good afternoon, calm and ready",
        "Just the essentials today",
    )

    private val Evening = listOf(
        "Good evening",
        "Winding down smoothly",
        "Hope today went well",
        "Calm evening ahead",
        "Evening, ready when you are",
        "Time to relax a little",
        "Quiet evening, clear queue",
        "Settling in for the night",
        "Easy evening transfers",
        "All clear this evening",
        "Soft light, steady speeds",
        "Enjoy the slower pace",
        "Good evening, take it easy",
        "A peaceful end to the day",
        "Queue is open for tonight",
        "Nothing waiting on you",
        "Unwind, we'll handle the rest",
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
        "Happy Friday, almost there",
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

    // General festivals (New Year, Holi, Diwali, Christmas only)
    private val NewYear = listOf(
        "Happy New Year, fresh queue ahead",
        "New year, same clean speeds",
        "Cheers to a calmer year",
        "First downloads of the new year",
        "Happy New Year, take it easy today",
        "New calendar, zero clutter",
        "Here is to a good year ahead",
        "Starting the year with plenty of storage",
    )

    private val Holi = listOf(
        "Happy Holi, keep the phone dry",
        "Wishing you a bright, colorful Holi",
        "Happy Holi, hope the colors wash off eventually",
        "Gujiya first, downloads later",
        "Happy Holi, enjoy the chaos",
        "Colors everywhere, queue still clean",
        "Have a joyful and safe Holi",
    )

    private val Diwali = listOf(
        "Happy Diwali, wishing you light and warmth",
        "Diwali lights on, downloads running smooth",
        "Happy Diwali, save room for sweets",
        "Bright lights and a quiet evening",
        "Wishing you a peaceful and happy Diwali",
        "Happy Diwali, hope tonight feels warm",
        "Lights up, stress down. Happy Diwali",
    )

    private val Christmas = listOf(
        "Merry Christmas, hope today feels cozy",
        "Warm wishes this Christmas",
        "Merry Christmas, no rush today",
        "Hot cocoa and steady downloads",
        "Quiet winter day, Merry Christmas",
        "Hope your Christmas is calm and bright",
        "Merry Christmas, take a real break",
        "Cozy lights and an easy queue",
    )

    private val HumorousAndTeasing = listOf(
        "Your storage is sweating right now",
        "Another 4K file? Bold choice",
        "Back again? You missed me",
        "Don't worry, I won't judge your queue",
        "Pretending to be productive today?",
        "Your Wi-Fi is doing its best",
        "Still hoarding files you'll watch someday?",
        "Go drink some water, I'll wait",
        "Checked your free space lately?",
        "Ah yes, one more quick download",
        "Your router just sighed",
        "Downloading now, organizing never",
        "Let's act like you need all of these",
        "I saw you open this just to stare",
        "No pressure, your queue is only judging a little",
        "Saving it for later, again?",
        "Your battery says please be quick",
        "Wait, you actually finished watching the last one?",
        "Just you, me, and suspiciously large files",
        "Look who's back before finishing the first file",
        "Tell your storage I said sorry",
        "One more link won't hurt, probably",
        "You call it hoarding, I call it archiving",
        "Speed looks good, don't jinx it",
        "Taking a break from doing nothing?",
        "I'm fast, your Wi-Fi has to keep up",
        "Definitely watching this tonight, right?",
        "Your download folder is a museum at this point",
        "Yes, I'm still here. No, I didn't sleep",
        "Good call checking in, I was getting bored",
        "Don't look at the clock, just queue it",
        "Making your SD card work overtime",
        "Another day, another Linux ISO",
        "We both know you're not deleting old files",
    )

    private val CoolAndChill = listOf(
        "Keep it simple today",
        "Low key, high speed",
        "No noise, just signal",
        "Stay cool, let it run",
        "Easy pace, steady progress",
        "Do less, enjoy more",
        "Clean setup, smooth ride",
        "Nothing fancy, just works",
        "Good energy, zero drama",
        "Take your time, nothing's on fire",
        "Chill hours are always open",
        "Light load, fast lane",
        "Just cruising through today",
        "Less clutter, better mood",
        "Built to stay out of your way",
        "Quietly getting things done",
        "All signal, no static",
        "Easy does it",
        "Unbothered and on schedule",
        "Smooth hands, clear mind",
        "Move at your own speed",
        "No rush, no friction",
        "Keep your cool today",
        "Clean lines, calm head",
        "Simple tools, fewer headaches",
        "Let the background handle it",
        "Steady beats frantic",
        "Good day to keep it light",
    )

    private val CalmQuotes = listOf(
        "Slow is smooth, smooth is fast",
        "Small steps still move you forward",
        "Breathe out, drop your shoulders",
        "You don't have to finish everything today",
        "Quiet moments count too",
        "One thing at a time is plenty",
        "Peace is mostly knowing what to ignore",
        "Rest is part of the work",
        "Give today a little room",
        "Not everything needs an urgent answer",
        "Stillness makes the next step clearer",
        "A calm mind saves half the effort",
        "Let the small stuff pass",
        "Take a second before the next rush",
        "Good things rarely need shouting",
        "Notice what's already going right",
        "Simplicity is its own kind of comfort",
        "Pause for a beat, you're doing fine",
        "Leave some space between tasks",
        "Nothing wrong with an ordinary day",
        "Go gently with yourself today",
        "Steady progress beats loud plans",
        "A quiet hour fixes more than you think",
        "Keep what matters, skip the rest",
    )

    // Lunar dates (month 1-based, day range inclusive) for Holi and Diwali (2025-2035)
    private val HoliDates = mapOf(
        2025 to listOf(3 to 13, 3 to 14),
        2026 to listOf(3 to 3, 3 to 4),
        2027 to listOf(3 to 21, 3 to 22),
        2028 to listOf(3 to 10, 3 to 11),
        2029 to listOf(2 to 28, 3 to 1),
        2030 to listOf(3 to 19, 3 to 20),
        2031 to listOf(3 to 8, 3 to 9),
        2032 to listOf(3 to 26, 3 to 27),
        2033 to listOf(3 to 15, 3 to 16),
        2034 to listOf(3 to 4, 3 to 5),
        2035 to listOf(3 to 23, 3 to 24),
    )

    private val DiwaliDates = mapOf(
        2025 to listOf(10 to 20, 10 to 21),
        2026 to listOf(11 to 8, 11 to 9),
        2027 to listOf(10 to 28, 10 to 29),
        2028 to listOf(10 to 17, 10 to 18),
        2029 to listOf(11 to 5, 11 to 6),
        2030 to listOf(10 to 25, 10 to 26),
        2031 to listOf(11 to 13, 11 to 14),
        2032 to listOf(11 to 2, 11 to 3),
        2033 to listOf(10 to 22, 10 to 23),
        2034 to listOf(11 to 10, 11 to 11),
        2035 to listOf(10 to 30, 10 to 31),
    )

    val AllGreetingsCount: Int =
        EarlyMorning.size + Morning.size + Afternoon.size + Evening.size + LateNight.size +
            Monday.size + Friday.size + Weekend.size +
            NewYear.size + Holi.size + Diwali.size + Christmas.size +
            HumorousAndTeasing.size + CoolAndChill.size + CalmQuotes.size

    private fun festivalPool(calendar: Calendar): List<String>? {
        val year = calendar.get(Calendar.YEAR)
        val month = calendar.get(Calendar.MONTH) + 1 // 1..12
        val day = calendar.get(Calendar.DAY_OF_MONTH)

        if ((month == 12 && day == 31) || (month == 1 && day in 1..2)) return NewYear
        if (month == 12 && day in 24..26) return Christmas
        if (HoliDates[year]?.contains(month to day) == true) return Holi
        if (DiwaliDates[year]?.contains(month to day) == true) return Diwali
        return null
    }

    fun pickGreeting(calendar: Calendar = Calendar.getInstance()): String {
        val hour = calendar.get(Calendar.HOUR_OF_DAY)
        val dow = calendar.get(Calendar.DAY_OF_WEEK)
        val dayOfYear = calendar.get(Calendar.DAY_OF_YEAR)

        val festival = festivalPool(calendar)
        if (festival != null && festival.isNotEmpty()) {
            val idx = ((dayOfYear * 17) + hour) % festival.size
            return festival[idx.coerceAtLeast(0)]
        }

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
        val pool = base + dayExtra + HumorousAndTeasing + CoolAndChill + CalmQuotes
        val idx = ((dayOfYear * 31) + hour) % pool.size
        return pool[idx.coerceAtLeast(0)]
    }
}
