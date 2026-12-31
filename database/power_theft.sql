CREATE DATABASE IF NOT EXISTS power_theft_db;
USE power_theft_db;

CREATE TABLE IF NOT EXISTS admins (
  id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(80) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS consumers (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(120) NOT NULL,
  meter_number VARCHAR(60) NOT NULL UNIQUE,
  area VARCHAR(120) NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS meter_readings (
  id INT AUTO_INCREMENT PRIMARY KEY,
  consumer_id INT NOT NULL,
  source_kwh DECIMAL(10,2) NOT NULL,
  consumer_kwh DECIMAL(10,2) NOT NULL,
  loss_percent DECIMAL(6,2) NOT NULL,
  recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_reading_consumer FOREIGN KEY (consumer_id) REFERENCES consumers(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS alerts (
  id INT AUTO_INCREMENT PRIMARY KEY,
  consumer_id INT NOT NULL,
  severity ENUM('Low','Medium','High') DEFAULT 'Medium',
  message VARCHAR(500) NOT NULL,
  status ENUM('Open','Reviewed') DEFAULT 'Open',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_alert_consumer FOREIGN KEY (consumer_id) REFERENCES consumers(id) ON DELETE CASCADE
);

INSERT IGNORE INTO consumers(name,meter_number,area) VALUES
('Aarav Kumar','MTR-1001','North Zone'),
('Meera S','MTR-1002','Central Zone'),
('Ravi Kumar','MTR-1003','South Zone');
