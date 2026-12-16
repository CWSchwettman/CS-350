# CS 350 – Emerging Systems Architecture and Technologies

**Charles Schwettmann**  
Southern New Hampshire University

## Portfolio Overview

This repository showcases my embedded systems work using Python and the Raspberry Pi 4B. Throughout this course, I gained hands-on experience integrating hardware and software, implementing state machines, troubleshooting peripheral interfaces, and evaluating hardware architectures based on business and technical requirements.

## Project Artifacts

### Milestone Three – Morse Code Communication System

- File: `Milestone3.py`
- Developed a Morse code communication system using red and blue LEDs, a push button, and a 16x2 LCD.
- Implemented a state machine to transmit SOS and OK messages.
- Incorporated multithreading, message switching, timing controls, and hardware resource cleanup.

### Final Project – Smart Thermostat

- File: `Thermostat.py`
- Supporting documentation: `CS 350 Mod 7 Final.docx`
- Developed a functional smart thermostat prototype with heating, cooling, and off modes.
- Integrated GPIO, PWM, I2C temperature sensing, UART communication, and an LCD.
- Implemented adjustable temperature setpoints, LED status indicators, and periodic serial communication.
- Evaluated Raspberry Pi, Microchip, and NXP hardware architectures for potential production deployment.

## Module Eight Journal Reflection

### 1. Summarize the project and what problem it was solving.

My final project involved developing a smart thermostat prototype for SysTec that could monitor temperature, allow users to adjust temperature settings, and simulate heating and cooling operations. The system also needed to communicate its operating status to an external server. Using a Raspberry Pi, I combined several hardware components and software techniques into a single functional system. My Morse code project helped prepare me for this final project by introducing state machine development, hardware control, and timing management.

### 2. What did you do particularly well?

One of my strongest accomplishments was troubleshooting the hardware and software issues that occurred throughout the development process. I learned to isolate individual components, verify their functionality, and gradually integrate them into the larger system. I was particularly pleased with my implementation of state machines, multithreading, and hardware resource cleanup. Seeing the physical components respond correctly to my Python code was one of the most rewarding parts of this course.

### 3. Where could you improve?

I would like to improve my ability to troubleshoot hardware issues more efficiently and develop more comprehensive automated tests. I would also like to reduce my application logic's dependency on specific hardware components. Further separating these responsibilities would make the software easier to test without requiring the physical Raspberry Pi circuit. With additional development time, I would also explore secure wireless communication and additional error-recovery mechanisms.

### 4. What tools and/or resources are you adding to your support network?

Throughout this course, I became more comfortable using Raspberry Pi documentation, GPIO Zero, Adafruit libraries, Python StateMachine documentation, and Linux command-line tools. I also gained experience using SSH, Python virtual environments, and hardware manufacturer datasheets. These resources will continue to support my development as a software engineer, especially when working with embedded systems and emerging technologies.

### 5. What skills from this project will be particularly transferable to other projects and/or coursework?

The most transferable skills I gained include hardware and software integration, state machine design, multithreading, debugging, serial communication, and resource management. I also strengthened my ability to evaluate technical requirements and recommend hardware architectures based on performance, compatibility, security, and scalability. These skills will be valuable in future software engineering, embedded systems, cybersecurity, and Internet of Things projects.

### 6. How did you make this project maintainable, readable, and adaptable?

I organized my code into classes and methods with specific responsibilities, used descriptive variable names, and included comments explaining important functionality. I implemented state machines to separate operating modes and used synchronization mechanisms to coordinate shared resources between threads. I also incorporated structured shutdown procedures to properly release hardware resources. These practices make the programs easier to understand, troubleshoot, maintain, and expand as new requirements are introduced.

## AI Usage Acknowledgment

I used OpenAI's ChatGPT as a supplemental learning and technical assistance tool throughout this course. AI assistance supported troubleshooting, code refinement, technical explanations, documentation, and organization of this portfolio reflection. I personally assembled the hardware circuits, implemented and tested the software, and verified my projects' functionality. I take responsibility for the accuracy and integrity of my submitted work.

## AI Reference

OpenAI. (2026). ChatGPT [Large language model]. https://chatgpt.com/
