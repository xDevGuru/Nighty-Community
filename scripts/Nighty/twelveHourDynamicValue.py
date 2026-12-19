@nightyScript(
    name="12 Hour - Dynamic value",
    author="for positive",
    description="Adds a dynamic value for 12 hour local time", 
    usage="For rich presence dynamic values"
)
def twelveHourValue():
    
    def twelve():
        current_time = datetime.now().strftime('%I:%M %p')
        return current_time

    addDRPCValue("local_time_12", twelve)

twelveHourValue()
