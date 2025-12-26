CREATE DATABASE IF NOT EXISTS e_voting; 
USE e_voting;




DROP TABLE IF EXISTS voters;
DROP TABLE IF EXISTS candidates; 

CREATE TABLE voters (
    cnic_number VARCHAR(15) PRIMARY KEY,
    voter_name VARCHAR(100) NOT NULL,
    has_voted BOOLEAN NOT NULL DEFAULT 0,
    registration_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


INSERT INTO voters (cnic_number, voter_name, has_voted) VALUES
('12345-1234567-1', 'Ali Khan', 0),
('98765-9876543-2', 'Sara Ahmad', 0),
('54321-7654321-9', 'Usman Butt', 0),
('12103-8556241-9', 'Umair Baloch', 0), 
('12103-8556240-9', 'Umair', 0),        
('12103-8556241-2', 'Wasif', 0),
('12103-8556241-3', 'Sohaib', 0),
('12203-8536241-8', 'Bilal', 0),
('12303-8576241-5', 'Ali', 0),
('11103-8556621-8', 'Maham', 0),
('11603-8246221-8', 'Sania', 0),
('11203-8146721-2', 'Iqra', 0),
('21003-8506721-2', 'Muhammad', 0),
('31203-8146721-2', 'Arham', 0),
('41203-8146721-2', 'Iqra', 0);




CREATE TABLE candidates (
    candidate_id INT AUTO_INCREMENT PRIMARY KEY,
    candidate_name VARCHAR(100) NOT NULL UNIQUE,
    total_votes INT DEFAULT 0
);

INSERT INTO candidates (candidate_name) VALUES
('Imran Khan'),
('Nawaz Sharif'),
('Asif Ali Zardari');



SELECT * FROM voters;
SELECT * FROM candidates;