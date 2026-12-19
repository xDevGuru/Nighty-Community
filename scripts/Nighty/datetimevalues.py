@nightyScript(
    name="Date & Time Dynamic Values",
    author="Factz",
    description="Better Date/Time dynamic values, Example: 5:00 PM | Monday, January 1st, 2026",
    usage="{date_now} & {time_now} on User profile tab."
)
def DateTimeValues():

    def ordinal(n):
        if 11 <= (n % 100) <= 13:
            suffix = "th"
        else:
            suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
        return f"{n}{suffix}"

    def date_now():
        now = datetime.now()
        return now.strftime(f"%A, %B {ordinal(now.day)}, %Y")

    def time_now():
        return datetime.now().strftime("%#I:%M %p")

    addDRPCValue("date_now", date_now)
    addDRPCValue("time_now", time_now)

DateTimeValues() 