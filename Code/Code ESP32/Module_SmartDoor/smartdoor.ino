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
bool startDoor=false;
bool doorOpen=false;
bool buzzerState=false;

unsigned long startTime=0;
unsigned long doorOpenTime=0;
unsigned long buzzerTime=0;

/* PIR LED */
unsigned long pirLedTime = 0;
bool pirLedState = false;

/* ---------------- PIR ---------------- */
void checkPIR()
{
  int pirState = digitalRead(PIR_PIN);

  Serial.print("PIR: ");
  Serial.println(pirState);

  Blynk.virtualWrite(V3, pirState);

  if(pirState == HIGH)
  {
    Serial.println(">>> Motion detected!");

    pirLedTime = millis();
    pirLedState = true;

    digitalWrite(PIR_LED, HIGH);
  }
}

/* ---------------- PZEM ---------------- */
void readPZEM()
{
  float voltage = pzem.voltage();
  float current = pzem.current();
  float power = pzem.power();
  float energy = pzem.energy();

  Serial.println("----- PZEM -----");

  if(!isnan(voltage)) {
    Serial.print("Voltage: "); Serial.println(voltage);
    Blynk.virtualWrite(V12, voltage);
  }

  if(!isnan(current)) {
    Serial.print("Current: "); Serial.println(current);
    Blynk.virtualWrite(V13, current);
  }

  if(!isnan(power)) {
    Serial.print("Power: "); Serial.println(power);
    Blynk.virtualWrite(V14, power);
  }

  if(!isnan(energy)) {
    Serial.print("Energy: "); Serial.println(energy);
    Blynk.virtualWrite(V15, energy);
  }
}

/* ---------------- SERVO ---------------- */
void openServo(){
  Serial.println(">>> SERVO OPEN (90)");
  myServo.write(90);
}

void closeServo(){
  Serial.println(">>> SERVO CLOSE (0)");
  myServo.write(0);
}

/* ---------------- BLYNK ---------------- */

BLYNK_CONNECTED()
{
  Serial.println("Blynk Connected!");
}

BLYNK_WRITE(V1)
{
  int value=param.asInt();

  Serial.print("Blynk START: ");
  Serial.println(value);

  digitalWrite(LED_START,value);
  Blynk.virtualWrite(V4,value);

  startDoor=value;
  if(value==1) startTime=millis();
}

BLYNK_WRITE(V2)
{
  int value=param.asInt();

  Serial.print("Blynk OPEN: ");
  Serial.println(value);

  doorOpen=value;

  if(value==1)
  {
    openServo();
    doorOpenTime=millis();
    Blynk.virtualWrite(V5,1);
  }
  else closeDoor();
}

BLYNK_WRITE(V8)
{
  int value = param.asInt();

  Serial.print("Buzzer: ");
  Serial.println(value);

  digitalWrite(BUZZER,value);
  Blynk.virtualWrite(V9,value);

  buzzerState = value;
  if(value==1) buzzerTime = millis();
}

/* ---------------- TOUCH ---------------- */

void checkTouch()
{
  static bool lastState=false;
  bool state=digitalRead(TOUCH_PIN);

  if(state==HIGH && lastState==LOW)
  {
    Serial.println(">>> TOUCH DETECTED");

    if(doorOpen)
    {
      Serial.println("Touch -> CLOSE");
      closeDoor();
      digitalWrite(LED_START,LOW);
      Blynk.virtualWrite(V4,0);
    }
    else
    {
      Serial.println("Touch -> START");
      startDoor=true;
      startTime=millis();
      digitalWrite(LED_START,HIGH);
      Blynk.virtualWrite(V4,1);
    }
  }
  lastState=state;
}

/* ---------------- RFID ---------------- */

void checkRFID()
{
  if(!rfid.PICC_IsNewCardPresent()) return;
  if(!rfid.PICC_ReadCardSerial()) return;

  Serial.print("RFID UID: ");
  for(byte i=0;i<rfid.uid.size;i++)
  {
    Serial.print(rfid.uid.uidByte[i],HEX);
    Serial.print(" ");
  }
  Serial.println();

  if(startDoor)
  {
    Serial.println(">>> ACCESS GRANTED");

    startDoor=false;
    doorOpen=true;

    digitalWrite(LED_START,LOW);
    Blynk.virtualWrite(V4,0);

    openServo();
    doorOpenTime=millis();
     Blynk.virtualWrite(V5,1); 
  }

  rfid.PICC_HaltA();
}

/* ---------------- LOGIC ---------------- */

void doorLogic()
{
  unsigned long now=millis();

  if(startDoor && now-startTime>20000)
  {
    Serial.println("Start timeout");
    startDoor=false;
    digitalWrite(LED_START,LOW);
    Blynk.virtualWrite(V4,0);
  }

  if(doorOpen && now-doorOpenTime>30000 && !buzzerState)
  {
    Serial.println("Door open too long -> buzzer");

    buzzerState=true;
    buzzerTime=millis();

    digitalWrite(BUZZER,HIGH);
    Blynk.virtualWrite(V9,1);
  }

  if(buzzerState && now-buzzerTime>10000)
  {
    Serial.println("Stop buzzer -> closing");

    digitalWrite(BUZZER,LOW);
    Blynk.virtualWrite(V9,0);

    buzzerState=false;
    closeDoor();
  }

  if(pirLedState && now - pirLedTime > 10000)
  {
    Serial.println("PIR LED OFF");
    pirLedState = false;
    digitalWrite(PIR_LED, LOW);
  }
}

void closeDoor()
{
  Serial.println(">>> DOOR CLOSED");

  doorOpen=false;
  startDoor=false;

  closeServo();
  Blynk.virtualWrite(V5,0);
}

/* ---------------- SETUP ---------------- */

void setup()
{
  Serial.begin(115200);
  delay(1000);

  Serial.println("===== SMART DOOR START =====");

  pinMode(TOUCH_PIN,INPUT);
  pinMode(PIR_PIN,INPUT);

  pinMode(LED_START,OUTPUT);
  pinMode(PIR_LED,OUTPUT);
  pinMode(BUZZER,OUTPUT);

  myServo.attach(SERVO_PIN);
  closeServo();

  SPI.begin(SCK_PIN,MISO_PIN,MOSI_PIN,SS_PIN);
  rfid.PCD_Init();

  Serial.println("RFID Ready");

  pzemSerial.begin(9600, SERIAL_8N1, PZEM_RX, PZEM_TX);

  Serial.print("Connecting WiFi");
  WiFi.begin(ssid,pass);

  while(WiFi.status()!=WL_CONNECTED)
  {
    delay(500);
    Serial.print(".");
  }

  Serial.println("\nWiFi Connected!");

  Blynk.begin(BLYNK_AUTH_TOKEN,ssid,pass);

  timer.setInterval(200,checkTouch);
  timer.setInterval(200,checkRFID);
  timer.setInterval(500,doorLogic);
  timer.setInterval(500,checkPIR);
  timer.setInterval(2000,readPZEM);
}

/* ---------------- LOOP ---------------- */

void loop()
{
  Blynk.run();
  timer.run();
}
