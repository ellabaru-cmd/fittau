-- Part A, report 1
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
