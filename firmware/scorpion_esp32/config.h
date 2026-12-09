// config.h - firmware settings (diymore ROT3U arm, MG996 servos)

#ifndef SCORPION_CONFIG_H
#define SCORPION_CONFIG_H

#define BAUD_RATE   115200
#define NUM_JOINTS  6

// HOME speed: HOME_STEP_US every HOME_STEP_MS (= 1000 us/s)
#define HOME_STEP_US 20
#define HOME_STEP_MS 20

#define PIN_BASE        13
#define PIN_SHOULDER    14
#define PIN_ELBOW       27
#define PIN_WRIST_PITCH 26
#define PIN_WRIST_ROLL  25
#define PIN_GRIPPER     33

// Pulse limits (us), within 500-2500. Direction notes from calibration:
#define PULSE_MIN_US_BASE        500
#define PULSE_MAX_US_BASE        2500    // center 1500
#define PULSE_MIN_US_SHOULDER    500     // center 1400; lower = toward belly
#define PULSE_MAX_US_SHOULDER    2500
#define PULSE_MIN_US_ELBOW       500
#define PULSE_MAX_US_ELBOW       2500    // lower = straighter
#define PULSE_MIN_US_WRIST_PITCH 500
#define PULSE_MAX_US_WRIST_PITCH 2500    // lower = up
#define PULSE_MIN_US_WRIST_ROLL  500
#define PULSE_MAX_US_WRIST_ROLL  2500    // lower = clockwise, facing the claw
#define PULSE_MIN_US_GRIPPER     500     // open
#define PULSE_MAX_US_GRIPPER     2500    // closed; jaws touch ~1250, higher may stall

#endif
