-- PostgreSQL schema (production). Demo uses SQLite with the same tables.
CREATE TABLE customers (id SERIAL PRIMARY KEY, name TEXT, phone TEXT UNIQUE, do_not_call BOOLEAN DEFAULT FALSE);
CREATE TABLE technicians (id SERIAL PRIMARY KEY, name TEXT);
CREATE TABLE visits (id SERIAL PRIMARY KEY, customer_id INT REFERENCES customers(id),
                     visit_date DATE, slot TIME, appliance TEXT, status TEXT);
CREATE TABLE waiting_list (id SERIAL PRIMARY KEY, customer_id INT REFERENCES customers(id),
                           appliance TEXT, created_at TIMESTAMP DEFAULT now());
CREATE TABLE call_responses (id SERIAL PRIMARY KEY, visit_id INT REFERENCES visits(id),
                             keypress TEXT, status TEXT, message TEXT, created_at TIMESTAMP DEFAULT now());
CREATE TABLE schedule (id SERIAL PRIMARY KEY, technician_id INT REFERENCES technicians(id),
                       visit_date DATE, slot TIME, visit_id INT REFERENCES visits(id), reason TEXT,
                       UNIQUE (technician_id, visit_date, slot));  -- same slot cannot be booked twice

-- Tomorrow's schedule by technician:
SELECT t.name AS technician, s.slot, c.name AS customer, v.appliance, s.reason
FROM schedule s
JOIN technicians t ON t.id = s.technician_id
JOIN visits v ON v.id = s.visit_id
JOIN customers c ON c.id = v.customer_id
WHERE s.visit_date = CURRENT_DATE + 1
ORDER BY t.name, s.slot;
