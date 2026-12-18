/*
  OpenBlinkUp ESP32 optical LED transmitter prototype (EXPERIMENTAL).
  NOT VERIFIED compatible with Electric Imp / Smarter BlinkUp.
  DO NOT flash to existing bridge hardware without explicit approval.
  DO NOT transmit to real appliances without explicit approval.
  Uses only non-sensitive dummy test payload bytes.
*/
#include <Arduino.h>

// ====== CONFIG (bench test only) ======
static const int LED_PIN = 2;            // change for external LED driver
static const uint16_t FRAME_MS = 33;     // symbol duration ms (configurable)
static const bool USE_TRILEVEL = false;  // requires PWM-capable LED driver
static const uint8_t REPEAT_COUNT = 1;   // bench repeats
static const uint16_t GAP_MS = 500;      // gap between repeats
static const uint16_t IDLE_MS_BEFORE = 1000;
static const bool SERIAL_DIAGNOSTICS = true;

// Replace with frame bytes generated offline by:
// python -m openblinkup.cli encode --ssid LAB_TEST_SSID_24G --password LAB_TEST_PASSWORD_NOT_REAL --dummy-token --mode binary --frame-ms 33 --no-symbols
// Dummy example only (NOT a real provisioning frame for a real device).
static const uint8_t FRAME_BYTES[] = { 0xAA,0xAA,0xAA,0xAA,0xAA,0xAA,0xAA,0xAA, 0x2A, 0x01, 0x00, 0x00, 0x00 };
static const size_t FRAME_LEN = sizeof(FRAME_BYTES);

static inline void setLevel(uint8_t level) {
  // level: 0=dark, 1=mid, 2=light
  if (!USE_TRILEVEL) {
    digitalWrite(LED_PIN, level == 2 ? HIGH : LOW);
    return;
  }
  int duty = (level == 0) ? 0 : (level == 1) ? 128 : 255;
  ledcWrite(0, duty);
}

static void logLine(const String &s) {
  if (SERIAL_DIAGNOSTICS) Serial.println(s);
}

void transmitBinary(const uint8_t* bytes, size_t len) {
  size_t symbols = 0;
  for (size_t i = 0; i < len; i++) {
    uint8_t b = bytes[i];
    for (int bit = 7; bit >= 0; bit--) {
      bool one = ((b >> bit) & 1) != 0;
      setLevel(one ? 2 : 0);
      delay(FRAME_MS);
      symbols++;
    }
  }
  setLevel(0);
  logLine(String("tx binary symbols=") + symbols + " frame_ms=" + FRAME_MS);
}

void transmitTrilevelClocked(const uint8_t* bytes, size_t len) {
  size_t symbols = 0;
  for (size_t i = 0; i < len; i++) {
    uint8_t b = bytes[i];
    for (int bit = 7; bit >= 0; bit--) {
      bool one = ((b >> bit) & 1) != 0;
      setLevel(one ? 2 : 0);
      delay(FRAME_MS); symbols++;
      setLevel(1);
      delay(FRAME_MS); symbols++;
    }
  }
  setLevel(0);
  logLine(String("tx trilevel symbols=") + symbols + " frame_ms=" + FRAME_MS);
}

void setup() {
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);
  if (SERIAL_DIAGNOSTICS) {
    Serial.begin(115200);
    delay(200);
    Serial.println("OpenBlinkUp ESP32 transmitter (EXPERIMENTAL)");
    Serial.println("No real credentials. No appliance transmission without approval.");
  }
  if (USE_TRILEVEL) {
    ledcSetup(0, 5000, 8);
    ledcAttachPin(LED_PIN, 0);
  }
  delay(IDLE_MS_BEFORE);
  for (uint8_t r = 0; r < REPEAT_COUNT; r++) {
    logLine(String("repeat ") + (r + 1) + "/" + REPEAT_COUNT);
    if (USE_TRILEVEL) transmitTrilevelClocked(FRAME_BYTES, FRAME_LEN);
    else transmitBinary(FRAME_BYTES, FRAME_LEN);
    if (r + 1 < REPEAT_COUNT) delay(GAP_MS);
  }
  logLine("done");
}

void loop() {
  delay(1000); // no auto-repeat
}
