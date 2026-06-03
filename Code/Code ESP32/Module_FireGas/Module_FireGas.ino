#define BLYNK_TEMPLATE_ID "TMPL6nUscczLR"
#define BLYNK_TEMPLATE_NAME "ESP32FireGas"
#define BLYNK_AUTH_TOKEN "l4ZnklkDt66yMBh3NeoE_V9dwEVTgUOP"

#include <WiFi.h>
#include <BlynkSimpleEsp32.h>
#include <DHT.h>
#include <ESP32Servo.h>

// ===== WIFI =====
char ssid[] = "Phuc";
char pass[] = "12345678";

// ===== SENSOR =====
#define DHTPIN 33
#define DHTTYPE DHT11

#define MQ2_PIN 34
#define MQ7_PIN 32
#define FLAME_PIN 35

// ===== OUTPUT =====
#define PUMP_PIN 23
#define SERVO_PIN 22
#define BUZZER_PIN 21
#define POWER_PIN 18
#define WARNING_LED 19
#define FAN_PIN 25

DHT dht(DHTPIN, DHTTYPE);
Servo myServo;

BlynkTimer timer;

// ================= SENSOR DATA =================

void sendData() {

  float temp = dht.readTemperature();
  float hum = dht.readHumidity();

 int mq2 = readMQ(MQ2_PIN);
int mq7 = readMQ(MQ7_PIN);

int flame = fireDetected() ? 1 : 0;

  // ===== GỬI LÊN BLYNK =====
  if (!isnan(temp) && !isnan(hum)) {
    Blynk.virtualWrite(V11, temp);
    Blynk.virtualWrite(V13, hum);
  }

  Blynk.virtualWrite(V14, mq2);
  Blynk.virtualWrite(V15, mq7);
  Blynk.virtualWrite(V10, flame);

  // ===== SERIAL MONITOR =====
  Serial.println("\n========== SENSOR DATA ==========");

  Serial.print("Temperature: ");
  Serial.print(temp);
  Serial.println(" C");

  Serial.print("Humidity: ");
  Serial.print(hum);
  Serial.println(" %");

  Serial.print("MQ2 Gas: ");
  Serial.println(mq2);

  Serial.print("MQ7 CO: ");
  Serial.println(mq7);

  Serial.print("Flame Sensor: ");
  Serial.println(flame);

  if (flame == 1) {
    Serial.println("🔥 WARNING: FIRE DETECTED !");
  }

  Serial.println("=================================");
  Serial.println("Data sent to Blynk Cloud");
}

bool fireDetected(){

  int count = 0;

  for(int i=0;i<5;i++){

    if(digitalRead(FLAME_PIN) == 0){

      count++;
    }

    delay(10);
  }

  return count >= 3;
}
// ================= BLYNK CONTROL =================

BLYNK_WRITE(V0) {  // Pump
  int state = param.asInt();
  digitalWrite(PUMP_PIN, state);
  Blynk.virtualWrite(V5, state);

  if (state)
    Serial.println("Pump ON");
  else
    Serial.println("Pump OFF");
}

BLYNK_WRITE(V1) {  // Servo
  int state = param.asInt();

 if (state == 1) {

  setServoAngle(90);

  Serial.println("Servo OPEN");

} else {

  setServoAngle(0);

  Serial.println("Servo CLOSE");
}

  Blynk.virtualWrite(V6, state);
}

BLYNK_WRITE(V2) {  // Buzzer
  int state = param.asInt();
  digitalWrite(BUZZER_PIN, state);
  Blynk.virtualWrite(V7, state);

  if (state)
    Serial.println("Buzzer ON - Alarm Sound");
  else
    Serial.println("Buzzer OFF");
}

BLYNK_WRITE(V3) {  // Power
  int state = param.asInt();
  digitalWrite(POWER_PIN, state);
  Blynk.virtualWrite(V8, state);

  if (state)
    Serial.println("Power ON");
  else
    Serial.println("Power OFF");
}

BLYNK_WRITE(V4) {  // Warning LED
  int state = param.asInt();
  digitalWrite(WARNING_LED, state);
  Blynk.virtualWrite(V9, state);

  if (state)
    Serial.println("Warning LED ON");
  else
    Serial.println("Warning LED OFF");
}

BLYNK_WRITE(V16) {  // Fan
  int state = param.asInt();
  digitalWrite(FAN_PIN, state);
  Blynk.virtualWrite(V17, state);

  if (state)
    Serial.println("Fan ON");
  else
    Serial.println("Fan OFF");
}

// ================= WIFI CONNECT =================

void connectWiFi() {

  Serial.print("Connecting to WiFi: ");
  Serial.println(ssid);

  WiFi.begin(ssid, pass);

  int timeout = 0;

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
    timeout++;

    if (timeout > 20) {
      Serial.println("\n❌ WiFi connection FAILED!");
      return;
    }
  }

  Serial.println("\n✅ WiFi connected!");
  Serial.print("IP Address: ");
  Serial.println(WiFi.localIP());
}

int readMQ(int pin){

  long sum = 0;

  for(int i=0;i<10;i++){

    sum += analogRead(pin);

    delay(2);
  }

  return sum / 10;
}

// ================= BLYNK CONNECT =================

void connectBlynk() {

  Serial.println("Connecting to Blynk Cloud...");

  Blynk.config(BLYNK_AUTH_TOKEN);

  if (Blynk.connect(5000)) {
    Serial.println("✅ Blynk Connected Successfully!");
  } else {
    Serial.println("❌ Blynk Connection FAILED!");
  }
}
void setServoAngle(int angle){

  myServo.attach(SERVO_PIN);

  myServo.write(angle);

  delay(500);

  myServo.detach();
}
// ================= SETUP =================

void setup() {

  Serial.begin(115200);

  Serial.println("\n=================================");
  Serial.println("SMART FIRE & GAS MONITOR SYSTEM");
  Serial.println("ESP32 STARTING...");
  Serial.println("=================================");

  pinMode(PUMP_PIN, OUTPUT);
  pinMode(BUZZER_PIN, OUTPUT);
  pinMode(POWER_PIN, OUTPUT);
  pinMode(WARNING_LED, OUTPUT);
  pinMode(FAN_PIN, OUTPUT);
  pinMode(FLAME_PIN, INPUT);

  digitalWrite(PUMP_PIN, LOW);
  digitalWrite(BUZZER_PIN, LOW);
  digitalWrite(WARNING_LED, LOW);
  digitalWrite(FAN_PIN, LOW);
  digitalWrite(POWER_PIN, HIGH);

  setServoAngle(0);

  dht.begin();

 
  // ===== KẾT NỐI WIFI =====
  connectWiFi();
 WiFi.setAutoReconnect(true);
  WiFi.persistent(true);
  // ===== KẾT NỐI BLYNK =====
  connectBlynk();

  timer.setInterval(5000L, sendData);

  Serial.println("System Ready !");
}

// ================= LOOP =================
void loop() {

  // ===== WIFI RECONNECT =====

  if(WiFi.status() != WL_CONNECTED){

    static unsigned long lastReconnect = 0;

    if(millis() - lastReconnect > 10000){

      Serial.println("WiFi reconnecting...");

      WiFi.disconnect();

      WiFi.begin(ssid, pass);

      lastReconnect = millis();
    }
  }

  // ===== BLYNK RECONNECT =====

  if(WiFi.status() == WL_CONNECTED && !Blynk.connected()){

    static unsigned long lastBlynkReconnect = 0;

    if(millis() - lastBlynkReconnect > 10000){

      Serial.println("Blynk reconnecting...");

      Blynk.connect();

      lastBlynkReconnect = millis();
    }
  }

  Blynk.run();

  timer.run();
}
