-- =====================================================================
-- FITTAU – דוחות SQL מחלק א׳ (סעיף 3), כפי שהוגשו
-- =====================================================================

-- Part A, report 1 (3.1): תפוסה לפי מועד קבוע
SET @now = '2027-01-11 10:00:00';   -- לפלט הדוגמה; במערכת: NOW()

SELECT FS.slot_id,
       FS.day_of_week,
       FS.start_time,
       FS.training_kind,
       COUNT(DISTINCT T.training_date) AS num_trainings,
       CASE
           WHEN COUNT(DISTINCT T.training_date) = 0 THEN 0
           ELSE ROUND(COUNT(R.trainee_id) / COUNT(DISTINCT T.training_date), 2)
       END AS avg_participants
FROM fixed_slot AS FS
     LEFT JOIN training AS T
          ON FS.slot_id = T.slot_id
          AND TIMESTAMP(T.training_date, FS.start_time) + INTERVAL 60 MINUTE <= @now
     LEFT JOIN registration AS R
          ON T.slot_id = R.slot_id
          AND T.training_date = R.training_date
          AND R.status = 'active'
GROUP BY FS.slot_id, FS.day_of_week, FS.start_time, FS.training_kind
ORDER BY avg_participants DESC, num_trainings DESC;

-- Part A, report 2 (3.2): העדפות מתאמנים לפי קבוצת גיל
SET @now = '2027-01-11 10:00:00';
SELECT
CASE
WHEN TIMESTAMPDIFF(YEAR, TR.birth_date, @now) <= 25 THEN 'עד 25'
WHEN TIMESTAMPDIFF(YEAR, TR.birth_date, @now) <= 35 THEN '26-35'
WHEN TIMESTAMPDIFF(YEAR, TR.birth_date, @now) <= 45 THEN '36-45'
WHEN TIMESTAMPDIFF(YEAR, TR.birth_date, @now) <= 55 THEN '46-55'
ELSE '56+'
END AS age_group,
COUNT(DISTINCT R.trainee_id) AS num_trainees,
COUNT(*) AS num_registrations,
SUM(FS.training_kind = 'special') AS special_regs,
SUM(FS.start_time < '12:00:00') AS morning_regs,
SUM(FS.start_time >= '12:00:00'
AND FS.start_time < '17:00:00') AS noon_regs,
SUM(FS.start_time >= '17:00:00') AS evening_regs,
SUM(R.amount_paid) AS extra_payments
FROM registration AS R
JOIN trainee AS TR ON TR.id_number = R.trainee_id
JOIN training AS T ON T.slot_id = R.slot_id
AND T.training_date = R.training_date
JOIN fixed_slot AS FS ON FS.slot_id = T.slot_id
WHERE R.status = 'active'
AND TIMESTAMP(T.training_date, FS.start_time) + INTERVAL 60 MINUTE <= @now
GROUP BY age_group
ORDER BY MIN(TIMESTAMPDIFF(YEAR, TR.birth_date, @now));

-- Part A, report 3 (3.3): פעילות מאמנים
SELECT TR.id_number,
TR.full_name,
COUNT(DISTINCT CASE WHEN FS.training_kind = 'regular' THEN T.slot_id END,
T.training_date) AS regular_trainings,
COUNT(CASE WHEN FS.training_kind = 'regular' THEN R.trainee_id END) AS regular_regs,
COUNT(DISTINCT CASE WHEN FS.training_kind = 'special' THEN T.slot_id END,
T.training_date) AS special_trainings,
COUNT(CASE WHEN FS.training_kind = 'special' THEN R.trainee_id END) AS special_regs,
COUNT(DISTINCT T.slot_id, T.training_date) AS total_trainings
FROM trainer AS TR
JOIN training AS T ON TR.id_number = T.trainer_id
JOIN fixed_slot AS FS ON T.slot_id = FS.slot_id
LEFT JOIN registration AS R
ON T.slot_id = R.slot_id
AND T.training_date = R.training_date
AND R.status = 'active'
WHERE TIMESTAMP(T.training_date, FS.start_time) + INTERVAL 60 MINUTE <= '2027-01-11 10:00:00'
GROUP BY TR.id_number, TR.full_name
ORDER BY total_trainings DESC, TR.full_name;

-- Part A, report 4 (3.4): ניצול הזכאות לאימונים מיוחדים
SELECT TR.id_number,
TR.full_name,
DATE_FORMAT(R.training_date, '%Y-%m') AS reg_month,
SUM(CASE WHEN R.status = 'active' THEN 1 ELSE 0 END) AS active_special_regs,
SUM(CASE WHEN R.status = 'active' AND R.is_paid = FALSE THEN 1 ELSE 0 END) AS free_regs,
SUM(CASE WHEN R.is_paid = TRUE THEN 1 ELSE 0 END) AS paid_regs,
SUM(R.amount_paid) AS total_extra_paid
FROM registration AS R
JOIN trainee AS TR ON TR.id_number = R.trainee_id
JOIN training AS T ON T.slot_id = R.slot_id
AND T.training_date = R.training_date
WHERE T.special_type_name IS NOT NULL
GROUP BY TR.id_number, TR.full_name, reg_month
ORDER BY TR.full_name, reg_month;

-- Part A, report 5 (3.5): סיכום יומי
SELECT T.training_date,
COUNT(DISTINCT T.slot_id) AS num_trainings,
SUM(CASE WHEN R.status = 'active' THEN 1 ELSE 0 END) AS active_regs,
SUM(CASE WHEN R.status = 'cancelled' THEN 1 ELSE 0 END) AS cancelled_regs,
SUM(CASE WHEN R.amount_paid IS NULL THEN 0 ELSE R.amount_paid END) AS total_extra_paid
FROM training AS T
JOIN fixed_slot AS FS ON FS.slot_id = T.slot_id
LEFT JOIN registration AS R
ON R.slot_id = T.slot_id
AND R.training_date = T.training_date
WHERE TIMESTAMP(T.training_date, FS.start_time) + INTERVAL 60 MINUTE <= '2027-01-11 10:00:00'
GROUP BY T.training_date
ORDER BY T.training_date;
