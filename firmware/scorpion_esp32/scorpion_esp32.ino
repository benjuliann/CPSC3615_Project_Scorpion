/*
 * scorpion_esp32.ino - The Scorpion: ESP32 servo firmware
 *
 * Purpose : Reads command lines over USB serial and drives the servos
 *           (50 Hz PWM). Protocol: see docs/protocol.md.
 * Owner   : Firmware team
 * Run     : Build and upload with PlatformIO + Arduino Framework
 */

#include <ESP32Servo.h>
#include "config.h"

const int PINS[NUM_JOINTS] = {
  PIN_BASE, PIN_SHOULDER, PIN_ELBOW, PIN_WRIST_PITCH, PIN_WRIST_ROLL, PIN_GRIPPER
};
Servo servos[NUM_JOINTS];

void setup() {
  Serial.begin(BAUD_RATE);
  for (int i = 0; i < NUM_JOINTS; i++) {
    servos[i].setPeriodHertz(50);
    servos[i].attach(PINS[i], 500, 2500);
    servos[i].writeMicroseconds(1400);  // start centered
    delay(300);                         // stagger startup current
  }
  Serial.println("Ready.");
}

void loop() {
  // TODO: HOME, per-joint limits from config.h, failsafe (FAILSAFE_MS)
  if (!Serial.available()) return;
  String line = Serial.readStringUntil('\n');
  line.trim();
  if (line.length() == 0) return;

  if (line == "PING") {
    Serial.println("OK");
    return;
  }

  int id, pulse;
  if (sscanf(line.c_str(), "J%d:%d", &id, &pulse) != 2) {
    Serial.println("The format must be J(joint number):(500 < value < 2500)");
  } else if (id < 0 || id >= NUM_JOINTS) {
    Serial.println("The joint value isn't 0-5");
  } else if (pulse < 500 || pulse > 2500) {
    Serial.println("The value is out of range");
  } else {
    servos[id].writeMicroseconds(pulse);
    Serial.println("OK");
  }
}
