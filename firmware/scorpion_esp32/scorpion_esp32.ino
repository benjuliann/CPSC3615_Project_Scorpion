// scorpion_esp32.ino - reads command lines over serial and drives the servos (protocol: README.md)

#include <ESP32Servo.h>
#include "config.h"

const int PINS[NUM_JOINTS] = {
  PIN_BASE, PIN_SHOULDER, PIN_ELBOW, PIN_WRIST_PITCH, PIN_WRIST_ROLL, PIN_GRIPPER
};
// Start/HOME pulse (us); must match the start angles in mips/scorpion.asm
const int START_US[NUM_JOINTS] = {1500, 2100, 900, 1500, 1500, 700};
const int PULSE_MIN[NUM_JOINTS] = {
  PULSE_MIN_US_BASE, PULSE_MIN_US_SHOULDER, PULSE_MIN_US_ELBOW,
  PULSE_MIN_US_WRIST_PITCH, PULSE_MIN_US_WRIST_ROLL, PULSE_MIN_US_GRIPPER
};
const int PULSE_MAX[NUM_JOINTS] = {
  PULSE_MAX_US_BASE, PULSE_MAX_US_SHOULDER, PULSE_MAX_US_ELBOW,
  PULSE_MAX_US_WRIST_PITCH, PULSE_MAX_US_WRIST_ROLL, PULSE_MAX_US_GRIPPER
};
Servo servos[NUM_JOINTS];
int current_us[NUM_JOINTS];

// Move each joint slowly back to START_US, claw (J5) to base (J0)
void home() {
  for (int i = NUM_JOINTS - 1; i >= 0; i--) {
    while (current_us[i] != START_US[i]) {
      current_us[i] += constrain(START_US[i] - current_us[i], -HOME_STEP_US, HOME_STEP_US);
      servos[i].writeMicroseconds(current_us[i]);
      delay(HOME_STEP_MS);
    }
  }
}

void setup() {
  Serial.begin(BAUD_RATE);
  // Claw (J5) to base (J0), so the arm doesn't jerk or drop on reset
  for (int i = NUM_JOINTS - 1; i >= 0; i--) {
    servos[i].setPeriodHertz(50);
    servos[i].attach(PINS[i], 500, 2500);
    servos[i].writeMicroseconds(START_US[i]);
    current_us[i] = START_US[i];
    delay(300);                         // stagger startup current
  }
  Serial.println("Ready.");
}

void loop() {
  if (!Serial.available()) return;
  String line = Serial.readStringUntil('\n');
  line.trim();
  if (line.length() == 0) return;

  if (line == "PING") {
    Serial.println("OK");
    return;
  }

  if (line == "HOME") {
    home();
    Serial.println("OK");
    return;
  }

  int id, pulse;
  if (sscanf(line.c_str(), "J%d:%d", &id, &pulse) != 2) {
    Serial.println("The format must be J(joint number):(500 <= value <= 2500)");
  } else if (id < 0 || id >= NUM_JOINTS) {
    Serial.println("The joint value isn't 0-5");
  } else if (pulse < PULSE_MIN[id] || pulse > PULSE_MAX[id]) {
    Serial.println("The value is out of range");
  } else {
    servos[id].writeMicroseconds(pulse);
    current_us[id] = pulse;
    Serial.println("OK");
  }
}
