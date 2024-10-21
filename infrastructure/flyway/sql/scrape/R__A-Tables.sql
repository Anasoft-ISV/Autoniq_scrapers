create table if not exists "L0_autobazar_eu" 
(
	id serial primary key,
	scraped timestamptz,
	data jsonb
);

create table if not exists "L0_autoscout24_com"
(
	id serial primary key,
	scraped timestamptz,
	data jsonb
);

create table if not exists "L0_mobile_de"
(
	id serial primary key,
	scraped timestamptz,
	data jsonb
);

CREATE TABLE IF NOT EXISTS "L0_freeze_autobazar_eu"
(
	id int4,
	scraped timestamptz,
	data_id text,
	data jsonb
);

CREATE TABLE IF NOT EXISTS "L0_freeze_autoscout24_com"
(
	id int4,
	scraped timestamptz,
	data_id text,
	data jsonb
);

CREATE TABLE IF NOT EXISTS "L0_freeze_mobile_de"
(
	id int4,
	scraped timestamptz,
	data_id text,
	data jsonb
);

CREATE TABLE IF NOT EXISTS portal
(
	portal_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
	portal_name text NOT NULL,
	portal_url text NOT NULL,
	portal_table_suffix text NOT NULL
);

CREATE TABLE IF NOT EXISTS "L1_cars"
(
	id int4 NOT NULL,
	portal_id UUID NOT NULL,
	scraped timestamptz NOT NULL,
	car_id text NOT NULL,
	unique_name text NOT NULL,
	vin text,
	title text,
	brand text,
	model text,
	body_work text,
	drive text,
	fuel text,
	engine_capacity numeric,
	engine_power numeric,
	gearbox text,
	mileage numeric,
	first_registration text,
	year int,
	category text,
	price numeric,
	equipment text[],
	url text,
	images text[],
	data jsonb
);

CREATE INDEX "L1_cars_id_portal_id_indx" ON "L1_cars"(id, portal_id);
CREATE INDEX "L1_cars_portal_id_indx" ON "L1_cars"(portal_id);

CREATE TABLE IF NOT EXISTS attribute_map
(
	attribute_name text not null,
	attribute_value text,
	portal_id UUID not null references portal(portal_id),
	attribute_normalized_value text,
	unique(attribute_name, attribute_value, portal_id)
);

CREATE TABLE IF NOT EXISTS "L1_cars_search"
(
	id int4 NOT NULL,
	portal_id UUID NOT NULL,
	car_id text NOT NULL,
	scraped timestamptz NOT NULL,
	mileage numeric,
	year int4,
	price numeric,
	vector tsvector NOT NULL
);

CREATE INDEX "L1_cars_search_id_portal_id_indx" ON "L1_cars_search"(id, portal_id);
CREATE INDEX "L1_cars_search_id_portal_id_vector_indx" ON "L1_cars_search"(id, portal_id, vector);

