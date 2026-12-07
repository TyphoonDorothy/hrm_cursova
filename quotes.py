import random

EMPLOYEE_QUOTES = [
    "Success is not a destination. It is a meeting that could have been an email",
    "Remember: teamwork makes the dream work, but individual accountability makes the spreadsheet work",
    "The only limit to your growth is the number of mandatory training modules remaining",
    "Believe in yourself as much as your company believes in quarterly performance reviews",
    "Yesterday is a closed ticket. Tomorrow is an unassigned task. Today is your opportunity to click Submit",
    "You cannot spell SUCCESS without U, and you cannot spell TEAMWORK without several other letters",
    "A company is only as strong as its weakest employee engagement survey",
]

ADMIN_QUOTES = [
    "Employees are the heart of every organization. HR is the circulatory system. Payroll is the heartbeat",
    "Diversity is our strength, inclusion is our strategy, and mandatory compliance training is our shared responsibility",
    "Behind every successful organization is an HR department wondering why nobody reads the handbook",
    "Remember, an employee is not merely a resource. An employee is a resource with feelings, aspirations, and a unique identifier in our database",
    "Finding the right candidate is like finding the missing piece of a puzzle, except the puzzle has 47 applicants",
    "A successful interview is a conversation where both parties discover whether their expectations are mutually unrealistic",
    "Don't judge a candidate by their cover letter. Judge them by their ability to answer questions about teamwork",
]

LOG_HOURS_QUOTES = [
    "Every second counts. Especially billable ones",
    "Work hard. Log harder",
    "If it wasn't logged, did it even happen?",
    "Be present. Be productive. Be recorded",
    "Time management is the art of managing time",
]

TIME_OFF_QUOTES = [
    "Rest is productive. Eventually",
    "Your well-being is our pending priority",
    "Work-life balance begins with a submitted request",
    "Take a break. Your responsibilities will miss you",
]

ATTENDANCE_QUOTES = [
    "Your past is recorded. Your future is punctual",
    "History never forgets to clock in",
    "Every day is a new attendance opportunity",
    "A consistent employee creates a consistent dataset",
]

HIRING_QUOTES = [
    {
        "text": "Every opportunity is a door waiting to be opened. Some doors lead to new careers, others lead to unexpected challenges, and some lead to a meeting room where your professional destiny awaits. The important thing is to keep knocking, even when the door requires additional authorization.",
        "author": "Global Institute of Career Possibilities",
    },
    {
        "text": "Growth begins when you step outside your comfort zone and enter the exciting world of new responsibilities. Remember that every new position is not merely a job title, but an opportunity to transform your skills into measurable organizational value.",
        "author": "Department of Human Potential",
    },
    {
        "text": "Opportunities do not always arrive with a notification. Sometimes they arrive disguised as additional responsibilities, unexpected emails, or a colleague asking whether you have a moment. Recognize the potential in every professional interaction.",
        "author": "Artificial Intelligence, Career Development Division",
    },
    {
        "text": "Never underestimate the power of internal opportunities. Sometimes the next chapter of your professional journey is not waiting somewhere beyond the organization, but right here, in another department, with a different set of responsibilities and an entirely new collection of mandatory training modules.",
        "author": "Chief Officer of Employee Mobility",
    },
    {
        "text": "Your talents are unique, your potential is unlimited, and your professional journey is yours to define. Explore new roles, embrace new challenges, and remember that the most valuable opportunity is the one that aligns your personal growth with the organization's strategic vision.",
        "author": "Global Synergy Research Foundation",
    },
]

CLAUDE_QUOTES = [
    "Be human. Think Claude.",
    "Your future is Claude-certified.",
    "Don't just work smarter. Work artificially smarter.",
    "Greatness begins with certification.",
    "Unlock your inner AI synergy.",
    "Claude today. Excellence tomorrow.",
    "Stay curious. Stay certified. Stay Claude.",
    "Your career deserves more tokens.",
    "AI waits for no employee.",
    "One certification. Infinite possibilities.",
    "Be the prompt behind the progress.",
    "Think outside the chatbot.",
    "Your potential is generative.",
    "Human intelligence meets certified intelligence.",
    "Don't let your skills become deprecated.",
    "Claude is calling. Are you certified?",
    "Prompt your way to greatness.",
    "The future has a certification requirement.",
    "Become the change. Become Claude-certified.",
    "Your professional evolution starts with Anthropic.",
]


def get_random_quotes(role: str | None = None) -> dict:
    pool = ADMIN_QUOTES if role == "admin" else EMPLOYEE_QUOTES
    return {
        "inspirational_quote": random.choice(pool),
        "log_hours_quote": random.choice(LOG_HOURS_QUOTES),
        "time_off_quote": random.choice(TIME_OFF_QUOTES),
        "attendance_quote": random.choice(ATTENDANCE_QUOTES),
        "hiring_quote": random.choice(HIRING_QUOTES),
        "claude_quote": random.choice(CLAUDE_QUOTES),
    }