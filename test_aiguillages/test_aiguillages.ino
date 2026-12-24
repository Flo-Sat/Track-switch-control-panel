/*
  Test of the track switch control card (MCP23017 I2C expanders)
  Arduino Nano

  Wiring:  Nano A4 -> SDA   |   Nano A5 -> SCL   |   GND -> GND (common ground!)
  Serial Monitor: 115200 baud

  Sequence (repeated forever):
    1. Scan the I2C bus and print every address found
    2. For each MCP23017 found (0x20..0x27): set all pins as outputs,
       then pulse each of the 16 outputs one by one
       (GPA0..GPA7 then GPB0..GPB7), like the Raspberry Pi program does
       (write the bit, wait PULSE_MS, write 0).

  Note: in the Python program, register 0x14 (OLATA, port A) = "devie"
        and register 0x15 (OLATB, port B) = "droit" (for non-inverted switches).
*/

#include <Wire.h>

// ---- Settings ----
const unsigned long PULSE_MS     = 300;   // pulse length (same as pulse() in i2c_manager.py)
const unsigned long BETWEEN_MS   = 700;   // pause between two outputs
const unsigned long CYCLE_PAUSE  = 5000;  // pause before the sequence restarts

// ---- MCP23017 registers (IOCON.BANK = 0) ----
const uint8_t IODIRA = 0x00;
const uint8_t IODIRB = 0x01;
const uint8_t OLATA  = 0x14;
const uint8_t OLATB  = 0x15;

uint8_t mcpFound[8];
uint8_t mcpCount = 0;

// Write one register, return true if the chip acknowledged
bool writeReg(uint8_t addr, uint8_t reg, uint8_t value) {
  Wire.beginTransmission(addr);
  Wire.write(reg);
  Wire.write(value);
  uint8_t err = Wire.endTransmission();
  if (err != 0) {
    Serial.print(F("  ! I2C error "));
    Serial.print(err);
    Serial.print(F(" at 0x"));
    Serial.print(addr, HEX);
    Serial.print(F(" reg 0x"));
    Serial.println(reg, HEX);
    return false;
  }
  return true;
}

void printHex(uint8_t v) {
  Serial.print(F("0x"));
  if (v < 0x10) Serial.print('0');
  Serial.print(v, HEX);
}

void scanBus() {
  Serial.println(F("\n===== I2C scan ====="));
  mcpCount = 0;
  uint8_t total = 0;

  for (uint8_t addr = 1; addr < 127; addr++) {
    Wire.beginTransmission(addr);
    if (Wire.endTransmission() == 0) {
      total++;
      Serial.print(F("Device found at "));
      printHex(addr);
      if (addr >= 0x20 && addr <= 0x27) {
        Serial.print(F("  (MCP23017)"));
        mcpFound[mcpCount++] = addr;
      }
      Serial.println();
    }
  }

  if (total == 0) {
    Serial.println(F("No I2C device found! Check SDA/SCL, GND and card power."));
  } else {
    Serial.print(total);
    Serial.print(F(" device(s), "));
    Serial.print(mcpCount);
    Serial.println(F(" MCP23017"));
  }
}

void pulse(uint8_t addr, uint8_t reg, uint8_t mask) {
  writeReg(addr, reg, mask);
  delay(PULSE_MS);
  writeReg(addr, reg, 0);
}

void testChip(uint8_t addr) {
  Serial.print(F("\n----- Testing MCP23017 "));
  printHex(addr);
  Serial.println(F(" -----"));

  // All pins as outputs, all outputs off
  if (!writeReg(addr, IODIRA, 0x00) || !writeReg(addr, IODIRB, 0x00)) {
    Serial.println(F("  Init failed, chip skipped"));
    return;
  }
  writeReg(addr, OLATA, 0x00);
  writeReg(addr, OLATB, 0x00);

  for (uint8_t port = 0; port < 2; port++) {
    uint8_t reg = (port == 0) ? OLATA : OLATB;
    for (uint8_t bit = 0; bit < 8; bit++) {
      uint8_t mask = 1 << bit;
      Serial.print(F("  "));
      printHex(addr);
      Serial.print(port == 0 ? F("  GPA") : F("  GPB"));
      Serial.print(bit);
      Serial.print(F("  (spec "));
      Serial.print(mask);
      Serial.print(port == 0 ? F(", devie)") : F(", droit)"));
      Serial.println();

      pulse(addr, reg, mask);
      delay(BETWEEN_MS);
    }
  }
}

void setup() {
  Serial.begin(115200);
  Wire.begin();
  Wire.setClock(100000);  // 100 kHz, same as the Raspberry Pi default
  delay(500);
  Serial.println(F("\nTrack switch card test - Arduino Nano"));
}

void loop() {
  scanBus();

  for (uint8_t i = 0; i < mcpCount; i++) {
    testChip(mcpFound[i]);
  }

  Serial.print(F("\nSequence finished, restarting in "));
  Serial.print(CYCLE_PAUSE / 1000);
  Serial.println(F(" s..."));
  delay(CYCLE_PAUSE);
}
