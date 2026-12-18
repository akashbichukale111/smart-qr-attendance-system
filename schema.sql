-- QRMark schema for MySQL 8 (utf8mb4).  Optional: the app can also create these tables by itself (python seed.py).
CREATE DATABASE IF NOT EXISTS qrattend CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE qrattend;

CREATE TABLE users (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	username VARCHAR(50) NOT NULL, 
	email VARCHAR(120), 
	name VARCHAR(120) NOT NULL, 
	`role` VARCHAR(10) NOT NULL, 
	is_admin BOOL NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	must_change BOOL NOT NULL, 
	active BOOL NOT NULL, 
	roll_no INTEGER, 
	short_code VARCHAR(10), 
	phone VARCHAR(20), 
	mentor_id INTEGER, 
	created_at DATETIME, 
	PRIMARY KEY (id), 
	UNIQUE (roll_no), 
	FOREIGN KEY(mentor_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE UNIQUE INDEX ix_users_username ON users (username);
CREATE UNIQUE INDEX ix_users_email ON users (email);

CREATE TABLE subjects (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	code VARCHAR(10) NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	kind VARCHAR(12) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE timetable_slots (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	day INTEGER NOT NULL, 
	period INTEGER NOT NULL, 
	start_time TIME NOT NULL, 
	end_time TIME NOT NULL, 
	subject_id INTEGER NOT NULL, 
	teacher_id INTEGER, 
	co_teacher_id INTEGER, 
	room VARCHAR(40), 
	note VARCHAR(60), 
	PRIMARY KEY (id), 
	FOREIGN KEY(subject_id) REFERENCES subjects (id), 
	FOREIGN KEY(teacher_id) REFERENCES users (id), 
	FOREIGN KEY(co_teacher_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE class_sessions (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	slot_id INTEGER, 
	custom_title VARCHAR(120), 
	custom_kind VARCHAR(30), 
	date DATE NOT NULL,  
	opened_at DATETIME NOT NULL, 
	closes_at DATETIME NOT NULL, 
	status VARCHAR(8) NOT NULL, 
	opened_by INTEGER, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_slot_date UNIQUE (slot_id, date), 
	FOREIGN KEY(slot_id) REFERENCES timetable_slots (id), 
	FOREIGN KEY(opened_by) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE attendance (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	session_id INTEGER NOT NULL, 
	student_id INTEGER NOT NULL, 
	marked_at DATETIME NOT NULL, 
	method VARCHAR(10) NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_session_student UNIQUE (session_id, student_id), 
	FOREIGN KEY(session_id) REFERENCES class_sessions (id), 
	FOREIGN KEY(student_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE INDEX ix_attendance_student_id ON attendance (student_id);
