#define BLYNK_TEMPLATE_ID "TMPL6T4XgCtCy"
#define BLYNK_TEMPLATE_NAME "Esp32Smartdoor"
#define BLYNK_AUTH_TOKEN "oczx3aGcF5XIB4i_Edw0jATDfiaEunHD"

#include <WiFi.h>
#include <BlynkSimpleEsp32.h>
#include <SPI.h>
#include <MFRC522.h>
#include <ESP32Servo.h>
#include <PZEM004Tv30.h>

/* WIFI */
char ssid[] = "Phuc";
char pass[] = "12345678";

/* RFID */
#define SS_PIN 5
#define RST_PIN 27
#define SCK_PIN 18
#define MOSI_PIN 23
#define MISO_PIN 19

/* SENSOR */
#define TOUCH_PIN 33
#define PIR_PIN 32
#define TRIG_PIN 26
#define ECHO_PIN 34

/* OUTPUT */
#define LED_START 22
#define PIR_LED 13
#define BUZZER 4
#define SERVO_PIN 25

/* PZEM */
#define PZEM_RX 16
#define PZEM_TX 17

HardwareSerial pzemSerial(2);
PZEM004Tv30 pzem(pzemSerial, PZEM_RX, PZEM_TX);

Servo myServo;
MFRC522 rfid(SS_PIN, RST_PIN);
BlynkTimer timer;

/* STATE */
bool doorOpen = false;

unsigned long pirTime = 0;
unsigned long faceTime = 0;
int lastMonth = -1;

/* -------- SERVO -------- */
void openDoor(){

  Serial.println(">>> DOOR OPEN");

  myServo.attach(SERVO_PIN);

  myServo.write(90);

  delay(500);

  myServo.detach();

  doorOpen = true;

  Blynk.virtualWrite(V5,1);
}

void closeDoor(){

  Serial.println(">>> DOOR CLOSE");

  myServo.attach(SERVO_PIN);

  myServo.write(0);

  delay(500);

  myServo.detach();

  doorOpen = false;

  Blynk.virtualWrite(V5,0);
}

/* -------- TOUCH -------- */
void checkTouch(){
  static bool last=false;
  bool s=digitalRead(TOUCH_PIN);

  if(s && !last){
    Serial.println(">>> TOUCH DETECTED");

    if(doorOpen){
      Serial.println("Touch -> CLOSE");
      closeDoor();
    }else{
      Serial.println("Touch -> OPEN");
      openDoor();
    }
  }
  last=s;
}

/* -------- PIR -------- */
void checkPIR(){

  static bool pirState = false;

  int state = digitalRead(PIR_PIN);

  // ===== PHÁT HIỆN CHUYỂN ĐỘNG =====

  if(state){

    pirTime = millis();

    digitalWrite(PIR_LED,HIGH);

    // chỉ gửi 1 lần
    if(!pirState){

      Serial.println(">>> PIR DETECTED");

      Blynk.virtualWrite(V3,1);

      pirState = true;
    }
  }

  // ===== HẾT CHUYỂN ĐỘNG =====

  if(pirState && millis() - pirTime > 15000){

    digitalWrite(PIR_LED,LOW);

    Blynk.virtualWrite(V3,0);

    pirState = false;

    Serial.println(">>> PIR CLEAR");
  }
}

/* -------- DISTANCE -------- */
float readDistance(){
  digitalWrite(TRIG_PIN,LOW); delayMicroseconds(2);
  digitalWrite(TRIG_PIN,HIGH); delayMicroseconds(10);
  digitalWrite(TRIG_PIN,LOW);

  long duration = pulseIn(ECHO_PIN,HIGH,30000);
  return duration * 0.034 / 2;
}

void checkDistance(){
  float d = readDistance();

static unsigned long lastPrint = 0;

if(millis() - lastPrint > 2000){
  Serial.print("Distance: ");
  Serial.print(d);
  Serial.println(" cm");
  lastPrint = millis();
}
  static bool faceState = false;

if(d > 0 && d < 10){

    if(!faceState){

      Serial.println(">>> FACE TRIGGER");

      faceTime = millis();

      digitalWrite(LED_START,HIGH);

      Blynk.virtualWrite(V4,1);
      Blynk.virtualWrite(V18,1);

      faceState = true;
    }

}else{

    if(faceState){

      Blynk.virtualWrite(V18,0);

      faceState = false;
    }
}

  if(millis() - faceTime > 30000){
    digitalWrite(LED_START,LOW);
    Blynk.virtualWrite(V4,0);
  }
}

/* -------- RFID -------- */
void checkRFID(){
  if(!rfid.PICC_IsNewCardPresent()) return;
  if(!rfid.PICC_ReadCardSerial()) return;

  Serial.print(">>> RFID UID: ");
  for(byte i=0;i<rfid.uid.size;i++){
    Serial.print(rfid.uid.uidByte[i],HEX);
    Serial.print(" ");
  }
  Serial.println();

  if(!doorOpen){
    Serial.println("RFID -> OPEN DOOR");
    openDoor();
  }else{
    Serial.println("RFID -> DOOR ALREADY OPEN");
  }

  rfid.PICC_HaltA();
  rfid.PCD_StopCrypto1();
}

/* -------- PZEM -------- */
void readPZEM(){
  if(WiFi.status() != WL_CONNECTED){
    return;
  }
  float v=pzem.voltage();
  float i=pzem.current();
  float p=pzem.power();
  float e=pzem.energy();

  Serial.println("----- PZEM -----");

  if(!isnan(v)){
    Serial.print("Voltage: "); Serial.println(v);
    Blynk.virtualWrite(V12,v);
  }

  if(!isnan(i)){
    Serial.print("Current: "); Serial.println(i);
    Blynk.virtualWrite(V13,i);
  }

  if(!isnan(p)){
    Serial.print("Power: "); Serial.println(p);
    Blynk.virtualWrite(V14,p);
  }

  if(!isnan(e)){
    Serial.print("Energy: "); Serial.println(e);
    Blynk.virtualWrite(V15,e);
  }
  if(isnan(v) || isnan(i)){
  Serial.println("PZEM ERROR!");
  }
}
/* ---------Reset điện năng---------------*/
void checkResetMonth() {

  struct tm timeinfo;

  if(!getLocalTime(&timeinfo)){
    return;
  }

  int currentMonth = timeinfo.tm_mon + 1;

  if(lastMonth == -1){
    lastMonth = currentMonth;
  }

  // sang tháng mới
  if(currentMonth != lastMonth){

    Serial.println("===== RESET ENERGY MONTH =====");

    pzem.resetEnergy();

    lastMonth = currentMonth;

    Serial.println("PZEM ENERGY RESET DONE");
  }
}
/* -------- BLYNK -------- */
BLYNK_CONNECTED() {
  Serial.println(">>> BLYNK CONNECTED");
}

BLYNK_WRITE(V2){
  int val = param.asInt();

  Serial.print("Blynk V2: ");
  Serial.println(val);

  if(val) openDoor();
  else closeDoor();
}

BLYNK_WRITE(V8){
  int val = param.asInt();

  Serial.print("Buzzer: ");
  Serial.println(val);

  digitalWrite(BUZZER,val);
  Blynk.virtualWrite(V9,val);
}

/* -------- SETUP -------- */

void setup(){
  Serial.begin(115200);
  delay(1000);

  Serial.println("===== SMART DOOR START =====");

  pinMode(TOUCH_PIN,INPUT);
  pinMode(PIR_PIN,INPUT);
  pinMode(TRIG_PIN,OUTPUT);
  pinMode(ECHO_PIN,INPUT);

  pinMode(LED_START,OUTPUT);
  pinMode(PIR_LED,OUTPUT);
  pinMode(BUZZER,OUTPUT);

  myServo.attach(SERVO_PIN);
  closeDoor();

  SPI.begin(SCK_PIN,MISO_PIN,MOSI_PIN,SS_PIN);
  rfid.PCD_Init();
  Serial.println("RFID READY");

  pzemSerial.begin(9600, SERIAL_8N1, PZEM_RX, PZEM_TX);

Serial.print("Connecting WiFi: ");
Serial.println(ssid);

WiFi.begin(ssid, pass);

WiFi.setAutoReconnect(true);
WiFi.persistent(true);
timer.setInterval(60000L, checkResetMonth);

while (WiFi.status() != WL_CONNECTED) {
  delay(500);
  Serial.print(".");
}


Serial.println("\n>>> WIFI CONNECTED");
Serial.print("IP: ");
Serial.println(WiFi.localIP());

configTime(7 * 3600, 0, "pool.ntp.org");

Serial.println("Connecting to Blynk...");

Blynk.config(BLYNK_AUTH_TOKEN);

Blynk.connect(5000);

  timer.setInterval(300L,checkTouch);
  timer.setInterval(500L,checkRFID);
  timer.setInterval(1000L,checkPIR);
  timer.setInterval(1000L,checkDistance);
  timer.setInterval(10000L,readPZEM);
}

/* -------- LOOP -------- */
void loop(){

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
