/*
 * config.h - The Scorpion: firmware settings.
 * Defaults; see docs/protocol.md.
 * Kit: diymore ROT3U 6DOF arm, MG996 servos.
 */

#ifndef SCORPION_CONFIG_H
#define SCORPION_CONFIG_H

#define BAUD_RATE   115200
#define NUM_JOINTS  6
#define FAILSAFE_MS 2000

// HOME speed: each joint moves HOME_STEP_US every HOME_STEP_MS (20/20 = 1000 us/s)
#define HOME_STEP_US 20
#define HOME_STEP_MS 20

// Servo pins: 0 base, 1 shoulder, 2 elbow, 3 wrist pitch, 4 wrist roll, 5 gripper
#define PIN_BASE        13  
#define PIN_SHOULDER    14  
#define PIN_ELBOW       27  
#define PIN_WRIST_PITCH 26
#define PIN_WRIST_ROLL  25
#define PIN_GRIPPER     33

// Per-joint pulse limits in microseconds.
// Must be tuned per servo on the real arm, and must stay within 500-2500.
// Gripper: set the "closed" limit before the claw fully closes, so it
// does not stall on an object.
#define PULSE_MIN_US_BASE        500
#define PULSE_MAX_US_BASE        2500    // Center is 1500
#define PULSE_MIN_US_SHOULDER    500     // Center is 1400, Increments going below 1400 = rotates towards belly, and above 1400 = rotate opposite of belly.
#define PULSE_MAX_US_SHOULDER    2500
#define PULSE_MIN_US_ELBOW       500
#define PULSE_MAX_US_ELBOW       2500      // the lower the number the more it straightens, higher = bends
#define PULSE_MIN_US_WRIST_PITCH 500
#define PULSE_MAX_US_WRIST_PITCH 2500   // the lower the number the more it goes upwards
#define PULSE_MIN_US_WRIST_ROLL  500
#define PULSE_MAX_US_WRIST_ROLL  2500     // the lower the number it rotates clockwise when you face towards the claw.
#define PULSE_MIN_US_GRIPPER     500     // Open
#define PULSE_MAX_US_GRIPPER     2500    // Closed; jaws touch ~1250, values above that may stall the servo

#endif  // SCORPION_CONFIG_H