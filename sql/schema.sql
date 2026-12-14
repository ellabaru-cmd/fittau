-- =====================================================================
-- FITTAU – normalized relational schema (MySQL 8)
-- Derived from the course-notation ERD (FITTAU_ERD_course.drawio)
-- NOTE: this script DROPS and recreates the `fittau` schema from scratch.
--       All existing data in `fittau` will be deleted.
-- =====================================================================

DROP SCHEMA IF EXISTS fittau;

CREATE SCHEMA IF NOT EXISTS fittau
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;
USE fittau;

-- ---------------------------------------------------------------------
-- ISA (covering + disjoint): one table per subclass, no parent table.
-- The system-user attributes appear in both manager and trainee.
-- ---------------------------------------------------------------------
CREATE TABLE manager (
  id_number      CHAR(9)       NOT NULL,
  full_name      VARCHAR(100)  NOT NULL,
  phone          VARCHAR(15)   NOT NULL,
  birth_date     DATE          NOT NULL,
  email          VARCHAR(100)  NOT NULL,
  password_hash  VARCHAR(255)  NOT NULL,
  PRIMARY KEY (id_number),
  UNIQUE KEY uq_manager_email (email)
) ENGINE = InnoDB;

CREATE TABLE trainee (
  id_number                  CHAR(9)       NOT NULL,
  full_name                  VARCHAR(100)  NOT NULL,
  phone                      VARCHAR(15)   NOT NULL,
  birth_date                 DATE          NOT NULL,
  email                      VARCHAR(100)  NOT NULL,
  password_hash              VARCHAR(255)  NOT NULL,
  city                       VARCHAR(50)   NOT NULL,
  street                     VARCHAR(80)   NOT NULL,
  house_number               VARCHAR(10)   NOT NULL,
  registration_date          DATE          NOT NULL,
  health_declaration_signed  BOOLEAN       NOT NULL DEFAULT FALSE,
  is_approved                BOOLEAN       NOT NULL DEFAULT FALSE,
  PRIMARY KEY (id_number),
  UNIQUE KEY uq_trainee_email (email)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- Trainers (not system users). removal_date NULL = active trainer.
-- ---------------------------------------------------------------------
CREATE TABLE trainer (
  id_number     CHAR(9)       NOT NULL,
  full_name     VARCHAR(100)  NOT NULL,
  phone         VARCHAR(15)   NOT NULL,
  birth_date    DATE          NOT NULL,
  removal_date  DATE          NULL,
  PRIMARY KEY (id_number)
) ENGINE = InnoDB;

CREATE TABLE special_training_type (
  type_name           VARCHAR(50)   NOT NULL,
  difficulty          TINYINT       NOT NULL,
  max_participants    TINYINT       NOT NULL,
  registration_price  DECIMAL(8,2)  NOT NULL,
  PRIMARY KEY (type_name),
  CONSTRAINT chk_difficulty   CHECK (difficulty BETWEEN 1 AND 5),
  CONSTRAINT chk_max_partic   CHECK (max_participants BETWEEN 1 AND 20),
  CONSTRAINT chk_special_price CHECK (registration_price >= 0)
) ENGINE = InnoDB;

-- N:M "מוסמך ל־" -> link table
CREATE TABLE trainer_certification (
  trainer_id  CHAR(9)      NOT NULL,
  type_name   VARCHAR(50)  NOT NULL,
  PRIMARY KEY (trainer_id, type_name),
  CONSTRAINT fk_cert_trainer FOREIGN KEY (trainer_id)
    REFERENCES trainer (id_number) ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT fk_cert_type FOREIGN KEY (type_name)
    REFERENCES special_training_type (type_name) ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- Weekly schedule
-- day_of_week: 1 = Sunday ... 7 = Saturday
-- ---------------------------------------------------------------------
CREATE TABLE fixed_slot (
  slot_id        INT                         NOT NULL AUTO_INCREMENT,
  day_of_week    TINYINT                     NOT NULL,
  start_time     TIME                        NOT NULL,
  training_kind  ENUM('regular','special')   NOT NULL,
  PRIMARY KEY (slot_id),
  UNIQUE KEY uq_slot_day_time (day_of_week, start_time),
  CONSTRAINT chk_day CHECK (day_of_week BETWEEN 1 AND 7)
) ENGINE = InnoDB;

-- Weak entity "אימון": key = owner key (slot_id) + partial key (training_date)
-- 1:N "מעביר"  -> trainer_id   (FK on the many side)
-- 1:N "משבץ"   -> assigned_by  (FK on the many side)
-- 0..1:N "מסוג" -> special_type_name (NULL for regular trainings)
CREATE TABLE training (
  slot_id            INT          NOT NULL,
  training_date      DATE         NOT NULL,
  trainer_id         CHAR(9)      NOT NULL,
  assigned_by        CHAR(9)      NOT NULL,
  special_type_name  VARCHAR(50)  NULL,
  PRIMARY KEY (slot_id, training_date),
  CONSTRAINT fk_training_slot FOREIGN KEY (slot_id)
    REFERENCES fixed_slot (slot_id) ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT fk_training_trainer FOREIGN KEY (trainer_id)
    REFERENCES trainer (id_number) ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT fk_training_manager FOREIGN KEY (assigned_by)
    REFERENCES manager (id_number) ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT fk_training_type FOREIGN KEY (special_type_name)
    REFERENCES special_training_type (type_name) ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE = InnoDB;

-- N:M "נרשם" -> link table with the relationship attributes.
-- PK (trainee, training) also blocks re-registering after a cancellation.
CREATE TABLE registration (
  trainee_id     CHAR(9)                     NOT NULL,
  slot_id        INT                         NOT NULL,
  training_date  DATE                        NOT NULL,
  registered_at  DATETIME                    NOT NULL,
  status         ENUM('active','cancelled')  NOT NULL DEFAULT 'active',
  cancelled_at   DATETIME                    NULL,
  is_paid        BOOLEAN                     NOT NULL DEFAULT FALSE,
  amount_paid    DECIMAL(8,2)                NOT NULL DEFAULT 0,
  PRIMARY KEY (trainee_id, slot_id, training_date),
  CONSTRAINT fk_reg_trainee FOREIGN KEY (trainee_id)
    REFERENCES trainee (id_number) ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT fk_reg_training FOREIGN KEY (slot_id, training_date)
    REFERENCES training (slot_id, training_date) ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT chk_reg_amount CHECK (amount_paid >= 0)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- Subscriptions
-- ---------------------------------------------------------------------
CREATE TABLE subscription_plan (
  plan_name        VARCHAR(20)   NOT NULL,
  duration_months  TINYINT       NOT NULL,
  price            DECIMAL(8,2)  NOT NULL,
  PRIMARY KEY (plan_name),
  CONSTRAINT chk_duration CHECK (duration_months > 0),
  CONSTRAINT chk_plan_price CHECK (price >= 0)
) ENGINE = InnoDB;

-- 1:N "ביצע" -> trainee_id ; 1:N "עבור" -> plan_name
-- end date is not stored: start_date + duration_months (derived, keeps 3NF)
CREATE TABLE subscription_purchase (
  purchase_id   INT           NOT NULL AUTO_INCREMENT,
  trainee_id    CHAR(9)       NOT NULL,
  plan_name     VARCHAR(20)   NOT NULL,
  purchased_at  DATETIME      NOT NULL,
  amount_paid   DECIMAL(8,2)  NOT NULL,
  start_date    DATE          NOT NULL,
  PRIMARY KEY (purchase_id),
  CONSTRAINT fk_purchase_trainee FOREIGN KEY (trainee_id)
    REFERENCES trainee (id_number) ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT fk_purchase_plan FOREIGN KEY (plan_name)
    REFERENCES subscription_plan (plan_name) ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT chk_purchase_amount CHECK (amount_paid >= 0)
) ENGINE = InnoDB;
