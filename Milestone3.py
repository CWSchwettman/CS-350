
"""Transmit Morse code messages using LEDs and a 16x2 LCD.

CS 350 - Milestone Three
Charles Schwettmann

Based on the instructor-provided Milestone3.py template.

Change History
--------------
Version 1.0: Instructor-provided initial development.
Version 2.0: Implemented Morse code transmission, message
             switching, timing, LCD feedback, and cleanup.
"""

from threading import Event, Lock, Thread
from time import sleep

import board
import digitalio
import adafruit_character_lcd.character_lcd as characterlcd

from gpiozero import Button, LED
from statemachine import State, StateMachine


# GPIO pin assignments.
RED_LED_PIN = 18
BLUE_LED_PIN = 23
BUTTON_PIN = 24

# Morse code timing in seconds.
DOT_DURATION = 0.500
DASH_DURATION = 1.500
SYMBOL_PAUSE = 0.250
LETTER_PAUSE = 0.750
WORD_PAUSE = 3.000

# Enable diagnostic console output.
DEBUG = True


class ManagedDisplay:
    """Manage the Raspberry Pi's 16x2 character LCD."""

    def __init__(self):
        """Initialize the LCD and its GPIO connections."""
        self.lcd_rs = digitalio.DigitalInOut(board.D17)
        self.lcd_en = digitalio.DigitalInOut(board.D27)
        self.lcd_d4 = digitalio.DigitalInOut(board.D5)
        self.lcd_d5 = digitalio.DigitalInOut(board.D6)
        self.lcd_d6 = digitalio.DigitalInOut(board.D13)
        self.lcd_d7 = digitalio.DigitalInOut(board.D26)

        self.lcd_columns = 16
        self.lcd_rows = 2

        self.lcd = characterlcd.Character_LCD_Mono(
            self.lcd_rs,
            self.lcd_en,
            self.lcd_d4,
            self.lcd_d5,
            self.lcd_d6,
            self.lcd_d7,
            self.lcd_columns,
            self.lcd_rows
        )

        self.lcd.clear()

    def cleanup_display(self):
        """Clear the LCD and release its GPIO resources."""
        self.lcd.clear()

        self.lcd_rs.deinit()
        self.lcd_en.deinit()
        self.lcd_d4.deinit()
        self.lcd_d5.deinit()
        self.lcd_d6.deinit()
        self.lcd_d7.deinit()

    def clear(self):
        """Clear the LCD screen."""
        self.lcd.clear()

    def update_screen(self, message):
        """Display the supplied message on the LCD."""
        self.lcd.clear()
        self.lcd.message = message


class CWMachine(StateMachine):
    """Transmit Morse code through LED state transitions."""

    # Available messages.
    MESSAGE_1 = "SOS"
    MESSAGE_2 = "OK"

    # Define the six state machine states.
    off = State(initial=True)
    dot = State()
    dash = State()
    dot_dash_pause = State()
    letter_pause = State()
    word_pause = State()

    # Define transitions between states.
    do_dot = off.to(dot) | dot.to(off)
    do_dash = off.to(dash) | dash.to(off)

    do_ddp = (
        off.to(dot_dash_pause) | dot_dash_pause.to(off)
    )

    do_lp = (
        off.to(letter_pause) | letter_pause.to(off)
    )

    do_wp = (
        off.to(word_pause) | word_pause.to(off)
    )

    # Morse code character dictionary.
    MORSE_DICT = {
        "A": ".-", "B": "-...", "C": "-.-.", "D": "-..",
        "E": ".", "F": "..-.", "G": "--.", "H": "....",
        "I": "..", "J": ".---", "K": "-.-", "L": ".-..",
        "M": "--", "N": "-.", "O": "---", "P": ".--.",
        "Q": "--.-", "R": ".-.", "S": "...", "T": "-",
        "U": "..-", "V": "...-", "W": ".--", "X": "-..-",
        "Y": "-.--", "Z": "--..", "0": "-----",
        "1": ".----", "2": "..---", "3": "...--",
        "4": "....-", "5": ".....", "6": "-....",
        "7": "--...", "8": "---..", "9": "----.",
        "+": ".-.-.", "-": "-....-", "/": "-..-.",
        "=": "-...-", ":": "---...", ".": ".-.-.-",
        "$": "...-..-", "?": "..--..", "@": ".--.-.",
        "&": ".-...", "\"": ".-..-.", "_": "..--.-",
        "|": "--...-", "(": "-.--.", ")": "-.--.-"
    }

    def __init__(self):
        """Initialize hardware and transmission controls."""
        self.red_light = LED(RED_LED_PIN)
        self.blue_light = LED(BLUE_LED_PIN)

        self.screen = ManagedDisplay()

        self.active_message = self.MESSAGE_1
        self.stop_event = Event()
        self.message_lock = Lock()
        self.transmission_thread = None

        super().__init__()

    def on_enter_dot(self):
        """Illuminate the red LED for 500 milliseconds."""
        if DEBUG:
            print("* Changing state to red - dot")

        self.red_light.blink(
            on_time=DOT_DURATION,
            off_time=0,
            n=1,
            background=False
        )

    def on_exit_dot(self):
        """Ensure the red LED is turned off."""
        self.red_light.off()

    def on_enter_dash(self):
        """Illuminate the blue LED for 1500 milliseconds."""
        if DEBUG:
            print("* Changing state to blue - dash")

        self.blue_light.blink(
            on_time=DASH_DURATION,
            off_time=0,
            n=1,
            background=False
        )

    def on_exit_dash(self):
        """Ensure the blue LED is turned off."""
        self.blue_light.off()

    def on_enter_dot_dash_pause(self):
        """Pause for 250 milliseconds between symbols."""
        if DEBUG:
            print("* Pausing between symbols - 250ms")

        sleep(SYMBOL_PAUSE)

    def on_enter_letter_pause(self):
        """Pause for 750 milliseconds between letters."""
        if DEBUG:
            print("* Pausing between letters - 750ms")

        sleep(LETTER_PAUSE)

    def on_enter_word_pause(self):
        """Pause for 3000 milliseconds between words."""
        if DEBUG:
            print("* Pausing between words - 3000ms")

        sleep(WORD_PAUSE)

    def toggle_message(self):
        """Select the alternate message for transmission."""
        with self.message_lock:
            if self.active_message == self.MESSAGE_1:
                self.active_message = self.MESSAGE_2
            else:
                self.active_message = self.MESSAGE_1

            if DEBUG:
                print(
                    "* Next message: "
                    f"{self.active_message}"
                )

    def process_button(self):
        """Process a button press and select the next message."""
        if DEBUG:
            print("*** Button pressed")

        self.toggle_message()

    def run(self):
        """Start transmission in a separate thread."""
        self.transmission_thread = Thread(
            target=self.transmit,
            name="MorseTransmission"
        )

        self.transmission_thread.start()

    def transmit(self):
        """Continuously transmit the selected Morse message."""
        while not self.stop_event.is_set():

            # Preserve the message until transmission finishes.
            with self.message_lock:
                current_message = self.active_message

            self.screen.update_screen(
                f"Sending:\n{current_message}"
            )

            if DEBUG:
                print(f"\nTransmitting: {current_message}")

            word_list = current_message.upper().split()

            for word_index, word in enumerate(word_list):

                for letter_index, character in enumerate(word):

                    morse = self.MORSE_DICT.get(character)

                    if morse is None:
                        if DEBUG:
                            print(
                                "Unsupported character: "
                                f"{character}"
                            )
                        continue

                    for symbol_index, symbol in enumerate(morse):

                        # Transmit a dot or dash.
                        if symbol == ".":
                            self.do_dot()
                            self.do_dot()

                        elif symbol == "-":
                            self.do_dash()
                            self.do_dash()

                        # Pause between symbols.
                        if symbol_index < len(morse) - 1:
                            self.do_ddp()
                            self.do_ddp()

                    # Pause between letters.
                    if letter_index < len(word) - 1:
                        self.do_lp()
                        self.do_lp()

                # Pause between words.
                if word_index < len(word_list) - 1:
                    self.do_wp()
                    self.do_wp()

            # Separate consecutive message transmissions.
            self.do_wp()
            self.do_wp()

    def shutdown(self):
        """Finish transmission and release hardware resources."""
        self.stop_event.set()

        if self.transmission_thread is not None:
            self.transmission_thread.join()

        self.red_light.off()
        self.blue_light.off()

        self.red_light.close()
        self.blue_light.close()

        self.screen.cleanup_display()


def main():
    """Initialize and operate the Morse code application."""
    cw_machine = CWMachine()

    green_button = Button(
        BUTTON_PIN,
        pull_up=True,
        bounce_time=0.05
    )

    green_button.when_pressed = cw_machine.process_button

    try:
        cw_machine.run()

        while cw_machine.transmission_thread.is_alive():
            sleep(1)

    except KeyboardInterrupt:
        print("\nCleaning up. Exiting...")

    finally:
        green_button.close()
        cw_machine.shutdown()

        print("Shutdown complete.")


if __name__ == "__main__":
    main()
