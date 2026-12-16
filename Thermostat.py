#
# Thermostat - This is the Python code used to demonstrate
# the functionality of the thermostat that we have prototyped throughout
# the course. 
#
# This code works with the test circuit that was built for module 7.
#
# Functionality:
#
# The thermostat has three states: off, heat, cool
#
# The lights will represent the state that the thermostat is in.
#
# If the thermostat is set to off, the lights will both be off.
#
# If the thermostat is set to heat, the Red LED will be fading in 
# and out if the current temperature is blow the set temperature;
# otherwise, the Red LED will be on solid.
#
# If the thermostat is set to cool, the Blue LED will be fading in 
# and out if the current temperature is above the set temperature;
# otherwise, the Blue LED will be on solid.
#
# One button will cycle through the three states of the thermostat.
#
# One button will raise the setpoint by a degree.
#
# One button will lower the setpoint by a degree.
#
# The LCD display will display the date and time on one line and
# alternate the second line between the current temperature and 
# the state of the thermostat along with its set temperature.
#
# The Thermostat will send a status update to the TemperatureServer
# over the serial port every 30 seconds in a comma delimited string
# including the state of the thermostat, the current temperature
# in degrees Fahrenheit, and the setpoint of the thermostat.
#
#------------------------------------------------------------------
# Change History
#------------------------------------------------------------------
# Version   |   Description
#------------------------------------------------------------------
#    1          Initial Development
#------------------------------------------------------------------

##
## Import necessary to provide timing in the main loop
##
from time import sleep, monotonic
from datetime import datetime

##
## Imports required to allow us to build a fully functional state machine
##
from statemachine import StateMachine, State

##
## Imports necessary to provide connectivity to the 
## thermostat sensor and the I2C bus
##
import board
import adafruit_ahtx0

##
## These are the packages that we need to pull in so that we can work
## with the GPIO interface on the Raspberry Pi board and work with
## the 16x2 LCD display
##
# import board - already imported for I2C connectivity
import digitalio
import adafruit_character_lcd.character_lcd as characterlcd

## This imports the Python serial package to handle communications over the
## Raspberry Pi's serial port. 
import serial

##
## Imports required to handle our Button, and our PWMLED devices
##
from gpiozero import Button, PWMLED

##
## This package is necessary so that we can delegate the blinking
## lights to their own thread so that more work can be done at the
## same time
##
from threading import Thread, RLock, Event

##
## This is needed to get coherent matching of temperatures.
##

##
## DEBUG flag - boolean value to indicate whether or not to print 
## status messages on the console of the program
## 
DEBUG = True

# Coordinate shared hardware access between threads.
hardware_lock = RLock()

# Signal the background thread to terminate cleanly.
shutdown_event = Event()

##
## Create an I2C instance so that we can communicate with
## devices on the I2C bus.
##
i2c = board.I2C()

##
## Initialize our Temperature and Humidity sensor
##
thSensor = adafruit_ahtx0.AHTx0(i2c)

##
## Initialize our serial connection
##
## Because we imported the entire package instead of just importing Serial and
## some of the other flags from the serial package, we need to reference those
## objects with dot notation.
##
## e.g. ser = serial.Serial
##
ser = serial.Serial(
        port='/dev/ttyS0', # This would be /dev/ttyAM0 prior to Raspberry Pi 3
        baudrate = 115200, # This sets the speed of the serial interface in
                           # bits/second
        parity=serial.PARITY_NONE,      # Disable parity
        stopbits=serial.STOPBITS_ONE,   # Serial protocol will use one stop bit
        bytesize=serial.EIGHTBITS,      # We are using 8-bit bytes 
        timeout=1          # Configure a 1-second timeout
)

##
## Our two LEDs, utilizing GPIO 18, and GPIO 23
##
redLight = PWMLED(18, frequency=60)
blueLight = PWMLED(23, frequency=60)


##
## ManagedDisplay - Class intended to manage the 16x2 
## Display
##
## This code is largely taken from the work done in module 4, and
## converted into a class so that we can more easily consume the 
## operational capabilities.
##
class ManagedDisplay():
    ##
    ## Class Initialization method to setup the display
    ##
    def __init__(self):
        ##
        ## Setup the six GPIO lines to communicate with the display.
        ## This leverages the digitalio class to handle digital 
        ## outputs on the GPIO lines. There is also an analagous
        ## class for analog IO.
        ##
        ## You need to make sure that the port mappings match the
        ## physical wiring of the display interface to the 
        ## GPIO interface.
        ##
        ## compatible with all versions of RPI as of Jan. 2019
        ##
        self.lcd_rs = digitalio.DigitalInOut(board.D17)
        self.lcd_en = digitalio.DigitalInOut(board.D27)
        self.lcd_d4 = digitalio.DigitalInOut(board.D5)
        self.lcd_d5 = digitalio.DigitalInOut(board.D6)
        self.lcd_d6 = digitalio.DigitalInOut(board.D13)
        self.lcd_d7 = digitalio.DigitalInOut(board.D26)

        # Modify this if you have a different sized character LCD
        self.lcd_columns = 16
        self.lcd_rows = 2 

        # Initialise the lcd class
        self.lcd = characterlcd.Character_LCD_Mono(self.lcd_rs, self.lcd_en, 
                    self.lcd_d4, self.lcd_d5, self.lcd_d6, self.lcd_d7, 
                    self.lcd_columns, self.lcd_rows)

        # wipe LCD screen before we start
        self.lcd.clear()

    ##
    ## cleanupDisplay - Method used to cleanup the digitalIO lines that
    ## are used to run the display.
    ##
    def cleanupDisplay(self):
        # Clear the LCD first - otherwise we won't be abe to update it.
        self.lcd.clear()
        self.lcd_rs.deinit()
        self.lcd_en.deinit()
        self.lcd_d4.deinit()
        self.lcd_d5.deinit()
        self.lcd_d6.deinit()
        self.lcd_d7.deinit()
        
    ##
    ## clear - Convenience method used to clear the display
    ##
    def clear(self):
        self.lcd.clear()

    ##
    ## updateScreen - Convenience method used to update the message.
    ##
    def updateScreen(self, message):
        self.lcd.clear()
        self.lcd.message = message

    ## End class ManagedDisplay definition  

##
## Initialize our display
##
screen = ManagedDisplay()

##
## TemperatureMachine - This is our StateMachine implementation class.
## The purpose of this state machine is to manage the three states
## handled by our thermostat:
##
##  off
##  heat
##  cool
##
##
class TemperatureMachine(StateMachine):
    "A state machine designed to manage our thermostat"

    ##
    ## Define the three states for our machine.
    ##
    ##  off - nothing lit up
    ##  red - only red LED fading in and out
    ##  blue - only blue LED fading in and out
    ##
    off = State(initial = True)
    heat = State()
    cool = State()

    ##
    ## Default temperature setPoint is 72 degrees Fahrenheit
    ##
    setPoint = 72

    ##
    ## cycle - event that provides the state machine behavior
    ## of transitioning between the three states of our 
    ## thermostat
    ##
    cycle = (
        off.to(heat) |
        heat.to(cool) |
        cool.to(off)
    )

    ##
    ## on_enter_heat - Action performed when the state machine transitions
    ## into the 'heat' state
    ##
    def on_enter_heat(self):
        # Update the LED indicators for heating mode.
        self.updateLights()

        if(DEBUG):
            print("* Changing state to heat")

    ##
    ## on_exit_heat - Action performed when the statemachine transitions
    ## out of the 'heat' state.
    ##
    def on_exit_heat(self):
        # Stop the red LED when leaving heating mode.
        redLight.off()


    ##
    ## on_enter_cool - Action performed when the state machine transitions
    ## into the 'cool' state
    ##
    def on_enter_cool(self):
        # Update the LED indicators for cooling mode.
        self.updateLights()

        if(DEBUG):
            print("* Changing state to cool")
    
    ##
    ## on_exit_cool - Action performed when the statemachine transitions
    ## out of the 'cool' state.
    ##
    def on_exit_cool(self):
        # Stop the blue LED when leaving cooling mode.
        blueLight.off()

    ##
    ## on_enter_off - Action performed when the state machine transitions
    ## into the 'off' state
    ##
    def on_enter_off(self):
        self._led_pattern = None
        # Disable both LED indicators when the thermostat is off
        redLight.off()
        blueLight.off()

        if(DEBUG):
            print("* Changing state to off")
    
    ##
    ## processTempStateButton - Utility method used to send events to the 
    ## state machine. This is triggered by the button_pressed event
    ## handler for our first button
    ##
    def processTempStateButton(self):
        with hardware_lock:
            if(DEBUG):
                print("Cycling Temperature State")

            # Advance the thermpstat to its next operating mode.
            self.cycle()

    ##
    ## processTempIncButton - Utility method used to update the 
    ## setPoint for the temperature. This will increase the setPoint
    ## by a single degree. This is triggered by the button_pressed event
    ## handler for our second button
    ##
    def processTempIncButton(self):
        with hardware_lock:
            if(DEBUG):
                print("Increasing Set Point")

            # Increase the setpoint by one degree Fahrenheit.
            self.setPoint += 1

            # Reevaluate the LED indicators using the new setpoint.
            self.updateLights()

    ##
    ## processTempDecButton - Utility method used to update the 
    ## setPoint for the temperature. This will decrease the setPoint
    ## by a single degree. This is triggered by the button_pressed event
    ## handler for our third button
    ##
    def processTempDecButton(self):
        with hardware_lock:
            if(DEBUG):
                print("Decreasing Set Point")

            # Decrease the setpoint by one dedree Fahrenheit.
            self.setPoint -= 1

            # Reevaluate the LED indicators using the new setpoint.
            self.updateLights()

    ##
    ## updateLights - Utility method to update the LED indicators on the 
    ## Thermostat
    ##
    def updateLights(self):
        # Synchronize temperature decisions and LED operations.
        with hardware_lock:
            temp = self.getFahrenheit()
            state = self.current_state.id

            if state == "heat":
                desired = "red_pulse" if temp < self.setPoint else "red_solid"
            elif state == "cool":
                desired = "blue_pulse" if temp > self.setPoint else "blue_solid"
            else:
                desired = "off"

            # Avoid restarting an unchanged PWM pattern.
            if getattr(self, "_led_pattern", None) == desired:
                return

            redLight.off()
            blueLight.off()

            if desired == "red_pulse":
                redLight.pulse(fade_in_time=1, fade_out_time=1)
            elif desired == "red_solid":
                redLight.on()
            elif desired == "blue_pulse":
                blueLight.pulse(fade_in_time=1, fade_out_time=1)
            elif desired == "blue_solid":
                blueLight.on()

            self._led_pattern = desired

            if DEBUG:
                print(f"State: {state}")
                print(f"SetPoint: {self.setPoint}")
                print(f"Temp: {temp:.2f}")
                print(f"LED pattern: {desired}")

    def run(self):
        # Retain the thread reference for orderly shutdown.
        self.display_thread = Thread(
            target=self.manageMyDisplay,
            name="ThermostatDisplay"
        )
        self.display_thread.start()

    ##
    ## Get the temperature in Fahrenheit
    ##
    def getFahrenheit(self):
        # Prevent concurrent access to the I2C sensor.
        with hardware_lock:
            t = thSensor.temperature
            return (t * 9 / 5) + 32
    
    ##
    ##  Configure output string for the Thermostat Server
    ##
    def setupSerialOutput(self):
        # Format thermpstat status as a comma-delimited UART message.
        output = (
            f"{self.current_state.id},"
            f"{self.getFahrenheit():.2f},"
            f"{self.setPoint}\n"
        )

        return output
    
    ## Continue display output
    endDisplay = False

    ##
    ##  This function is designed to manage the LCD Display
    ##
    def manageMyDisplay(self):
        # Use monotonic timing to avoid clock-change interference.
        start_time = monotonic()
        next_serial = start_time + 30

        try:
            while not shutdown_event.is_set():
                now = monotonic()
                elapsed = now - start_time

                with hardware_lock:
                    current_time = datetime.now()
                    lcd_line_1 = current_time.strftime(
                        "%m/%d/%y %H:%M"
                    )

                    # Alternate the second LCD line every five seconds.
                    if int(elapsed / 5) % 2 == 0:
                        lcd_line_2 = (
                            f"Temp: {self.getFahrenheit():.1f} F"
                        )
                    else:
                        lcd_line_2 = (
                            f"{self.current_state.id.upper()} "
                            f"Set: {self.setPoint} F"
                        )

                    self.updateLights()

                    screen.updateScreen(
                        lcd_line_1[:16] + "\n" + lcd_line_2[:16]
                    )

                    # Send thermostat status every 30 seconds.
                    if now >= next_serial:
                        message = self.setupSerialOutput()
                        ser.write(message.encode("utf-8"))

                        if DEBUG:
                            print(f"UART: {message.strip()}")

                        next_serial += 30
                        if next_serial <= now:
                            next_serial = now + 30

                shutdown_event.wait(1)

        except Exception as error:
            print(f"Background thread error: {error}")
            shutdown_event.set()

    ## End class TemperatureMachine definition


##
## Setup our State Machine
##
tsm = TemperatureMachine()
tsm.run()


##
## Configure our green button to use GPIO 24 and to execute
## the method to cycle the thermostat when pressed.
##
greenButton = Button(24, pull_up=True, bounce_time=0.05)
greenButton.when_pressed = tsm.processTempStateButton

##
## Configure our Red button to use GPIO 25 and to execute
## the function to increase the setpoint by a degree.
##
redButton = Button(25, pull_up=True, bounce_time=0.05)
redButton.when_pressed = tsm.processTempIncButton

##
## Configure our Blue button to use GPIO 12 and to execute
## the function to decrease the setpoint by a degree.
##
blueButton = Button(12, pull_up=True, bounce_time=0.05)
blueButton.when_pressed = tsm.processTempDecButton

##
## Setup loop variable
##
# Keep the application running until shutdown is requested.
try:
    while not shutdown_event.wait(0.5):
        pass

except KeyboardInterrupt:
    print("Shutdown requested by user.")

finally:
    print("Cleaning up hardware resources...")
    shutdown_event.set()

    # Disable button callbacks before releasing hardware.
    for button in (greenButton, redButton, blueButton):
        button.when_pressed = None
        button.close()

    # Wait for the display thread to finish.
    tsm.display_thread.join()

    # Release each resource independently.
    cleanup_tasks = (
        ("Red LED", redLight.close),
        ("Blue LED", blueLight.close),
        ("LCD", screen.cleanupDisplay),
        ("UART", ser.close),
        ("I2C", i2c.deinit),
    )

    for name, cleanup in cleanup_tasks:
        try:
            cleanup()
            print(f"{name}: released")
        except Exception as error:
            print(f"{name} cleanup error: {error}")

    print("Thermostat shutdown complete.")
