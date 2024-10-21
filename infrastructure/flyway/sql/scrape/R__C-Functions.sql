CREATE OR REPLACE PROCEDURE land_autobazar_eu
(_scraped numeric, _scraped_data jsonb)
SET search_path FROM CURRENT
AS $$
	BEGIN
		INSERT INTO "L0_autobazar_eu"
		(scraped, data)
		SELECT 	to_timestamp(_scraped), sd.i
		FROM	jsonb_array_elements(_scraped_data) sd(i);
	END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE PROCEDURE land_autoscout24_com
(_scraped numeric, _scraped_data jsonb)
SET search_path FROM CURRENT
AS $$
	BEGIN
		INSERT INTO "L0_autoscout24_com"
		(scraped, data)
		SELECT 	to_timestamp(_scraped), sd.i
		FROM	jsonb_array_elements(_scraped_data) sd(i);
	END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE PROCEDURE land_mobile_de
(_scraped numeric, _scraped_data jsonb)
SET search_path FROM CURRENT
AS $$
	BEGIN
		INSERT INTO "L0_mobile_de"
		(scraped, data)
		SELECT 	to_timestamp(_scraped), sd.i
		FROM	jsonb_array_elements(_scraped_data) sd(i);
	END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE PROCEDURE freeze_autobazar_eu
()
SET search_path FROM CURRENT
AS $$
	BEGIN
		DELETE FROM "L0_freeze_autobazar_eu";

		INSERT INTO "L0_freeze_autobazar_eu"
		(id, scraped, data_id, data)
		with
		data as (
			select 	row_number() over(partition by data->>'id' order by scraped desc) as order_num,
					id, 
					scraped, 
					data->>'id' data_id, 
					data
		 	from 	"L0_autobazar_eu"
		 	where	scraped >= now()::date - interval '100 day'
		)
		select 	id, 
				scraped, 
				data_id, 
				data
		from 	data
		where 	order_num = 1;
	END;
$$ LANGUAGE plpgsql;


CREATE OR REPLACE PROCEDURE freeze_autoscout24_com
()
SET search_path FROM CURRENT
AS $$
	BEGIN
		DELETE FROM "L0_freeze_autoscout24_com";

		INSERT INTO "L0_freeze_autoscout24_com"
		(id, scraped, data_id, data)
		with
		data as (
			select 	row_number() over(partition by data->>'id' order by scraped desc) as order_num,
					id, 
					scraped, 
					data->>'id' data_id, 
					data
		 	from 	"L0_autoscout24_com"
		 	where	scraped >= now()::date - interval '100 day'
		)
		select 	id, 
				scraped, 
				data_id, 
				data
		from 	data
		where 	order_num = 1;
	END;
$$ LANGUAGE plpgsql;


CREATE OR REPLACE PROCEDURE freeze_mobile_de
()
SET search_path FROM CURRENT
AS $$
	BEGIN
		DELETE FROM "L0_freeze_mobile_de";

		INSERT INTO "L0_freeze_mobile_de"
		(id, scraped, data_id, data)
		with
		data as (
			select 	row_number() over(partition by data->>'id' order by scraped desc) as order_num,
					id, 
					scraped, 
					data->>'id' data_id, 
					data
		 	from 	"L0_mobile_de"
		 	where	scraped >= now()::date - interval '100 day'
		)
		select 	id, 
				scraped, 
				data_id, 
				data
		from 	data
		where 	order_num = 1;
	END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE PROCEDURE normalize_autobazar_eu
()
SET search_path FROM CURRENT
AS $$
	BEGIN
		DELETE FROM "L1_cars"
		WHERE portal_id = 'a1ed835b-9099-44b5-9cb7-894c0b11e26e'::UUID;
		
		INSERT INTO "L1_cars"
		(
			id, 
			portal_id,
			scraped,
			car_id,
			unique_name,
			vin,
			title,
			brand,
			model,
			body_work,
			drive,
			fuel,
			engine_capacity,
			engine_power,
			gearbox,
			mileage,
			first_registration,
			year,
			category,
			price,
			equipment,
			url,
			images,
			data
		)
		with
		data as (
			select 	id,
					'a1ed835b-9099-44b5-9cb7-894c0b11e26e'::UUID as portal_id,
					scraped,
					data_id as car_id,
					data ->> 'sefName' as unique_name,
					data ->> 'vin' as vin,
					data ->> 'title' as title,
					data ->> 'brandValue' as brand,
					data ->> 'carModelValue' as model,
					data ->> 'bodyworkValue' as body_work,
					data ->> 'driveValue' as drive,
					data ->> 'fuelValue' as fuel,
					(data ->> 'engineCapacity') as engine_capacity,
					(data ->> 'enginePower') as engine_power,
					data ->> 'gearboxValue' as gearbox,
					(data ->> 'mileage') as mileage,
					data ->> 'yearValue' as first_registration,
					data ->> 'categoryValue' as category,
					--(data ->> 'price') as price,
					--(data ->> 'priceCurrent') as current_price,
					--(data ->> 'listPrice') as list_price,
					--(data ->> 'finalPrice') as final_price,
					(data ->> 'finalPrice') as price,
					string_to_array(data ->> 'carEquipmentValue', ',') as equipment,
					'https://www.autobazar.eu/detail/' || (data ->> 'sefName') || '/' || (data ->> 'remoteId') || '/' as url,
					(
						select 	array_agg((ii.i -> 'previewUrls') ->> 'orig') 
						from 	(
									select	i.i
									from 	jsonb_array_elements(data -> 'images') i(i)
									
									union all
									
									select 	data -> 'image'
								) ii(i)
					) as images,
					data
			from 	"L0_freeze_autobazar_eu" c
		)
		select	d.id,
				d.portal_id,
				d.scraped,
				d.car_id,
				d.unique_name,
				d.vin,
				d.title,
				d.brand,
				d.model,
				d.body_work,
				d.drive,
				fm.attribute_normalized_value as fuel,
				d.engine_capacity::numeric as engine_capacity,
				d.engine_power::numeric as engine_power,
				d.gearbox,
				d.mileage::numeric as mileage,
				d.first_registration,
				(case d.first_registration when '' then null else d.first_registration end)::int as year,
				d.category,
				d.price::numeric as price,
				d.equipment,
				d.url,
				d.images,
				d.data
		from 	data d
				left join attribute_map fm on fm.portal_id = d.portal_id and fm.attribute_name = 'fuel' and fm.attribute_value = d.fuel;
	END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE PROCEDURE normalize_autoscout24_com
()
SET search_path FROM CURRENT
AS $$
	BEGIN
		DELETE FROM "L1_cars"
		WHERE portal_id = '00e9256b-1e3a-4b94-a7af-52fb12a67e6f'::UUID;
		
		INSERT INTO "L1_cars"
		(
			id, 
			portal_id,
			scraped,
			car_id,
			unique_name,
			vin,
			title,
			brand,
			model,
			body_work,
			drive,
			fuel,
			engine_capacity,
			engine_power,
			gearbox,
			mileage,
			first_registration,
			year,
			category,
			price,
			equipment,
			url,
			images,
			data
		)
		with
		data as (
			select	id,
					'00e9256b-1e3a-4b94-a7af-52fb12a67e6f'::UUID as portal_id,
					scraped,
					data_id as car_id,
					split_part(data ->> 'url', '/', 3) as unique_name,
					null::text as vin,
					(data -> 'vehicle') ->> 'modelVersionInput' as title,
					(data -> 'vehicle') ->> 'make' as brand,
					(data -> 'vehicle') ->> 'model' as model,
					null::text as body_work,
					null::text as drive,
					jsonb_path_query(data, '$.vehicleDetails[*] ? (@.iconName == "gas_pump").data'::jsonpath) #>> '{}' as fuel,
					null::text as engine_capacity,
					split_part(jsonb_path_query(data, '$.vehicleDetails[*] ? (@.iconName == "speedometer").data'::jsonpath) #>> '{}', ' ', 1) as engine_power,
					jsonb_path_query(data, '$.vehicleDetails[*] ? (@.iconName == "transmission").data'::jsonpath) #>> '{}' as gearbox,
					case (data -> 'tracking') ->> 'mileage' when 'unknown' then null::text else ((data -> 'tracking') ->> 'mileage') end as mileage,
					(data -> 'tracking') ->> 'firstRegistration' as first_registration,
					null::text as category,
					((data -> 'tracking') ->> 'price') as price,
					array[]::text[] as equipment,
					'https://www.autoscout24.com' || (data ->> 'url') as url,
					(
						select 	array_agg(i.i #>> '{}') 
						from 	jsonb_array_elements(data -> 'images') i(i)
					) as images,
					data
			from 	"L0_freeze_autoscout24_com"
		)
		select	d.id,
				d.portal_id,
				d.scraped,
				d.car_id,
				d.unique_name,
				d.vin,
				d.title,
				d.brand,
				d.model,
				d.body_work,
				d.drive,
				fm.attribute_normalized_value as fuel,
				replace(d.engine_capacity, ',', '.')::numeric as engine_capacity,
				replace((case d.engine_power when '-' then null else d.engine_power end), ',', '')::numeric as engine_power,
				d.gearbox,
				d.mileage::numeric as mileage,
				d.first_registration,
				(case split_part(d.first_registration, '-', 2) when '' then null else split_part(d.first_registration, '-', 2) end)::int as year,
				d.category,
				d.price::numeric as price,
				d.equipment,
				d.url,
				d.images,
				d.data
		from 	data d
				left join attribute_map fm on fm.portal_id = d.portal_id and fm.attribute_name = 'fuel' and fm.attribute_value = d.fuel;

	END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE PROCEDURE normalize_mobile_de
()
SET search_path FROM CURRENT
AS $$
	BEGIN
		DELETE FROM "L1_cars"
		WHERE portal_id = 'd8a8910b-e2ab-4f7e-9588-0223a3847723'::UUID;
		
		INSERT INTO "L1_cars"
		(
			id, 
			portal_id,
			scraped,
			car_id,
			unique_name,
			vin,
			title,
			brand,
			model,
			body_work,
			drive,
			fuel,
			engine_capacity,
			engine_power,
			gearbox,
			mileage,
			first_registration,
			year,
			category,
			price,
			equipment,
			url,
			images,
			data
		)
		with 
		data as (
			select 	id,
					'd8a8910b-e2ab-4f7e-9588-0223a3847723'::UUID as portal_id,
					scraped,
					data_id as car_id,
					data ->> 'id' as unique_name,
					null::text as vin,
					data ->> 'title' as title,
					data ->> 'make' as brand,
					data ->> 'model' as model,
					(data -> 'attr') ->> 'c' as body_work,
					null::text as drive,
					(data -> 'attr') ->> 'ft' as fuel,
					replace(split_part((data -> 'attr') ->> 'cc', CHR(160), 1), ',', '.') as engine_capacity,
					replace(split_part((data -> 'attr') ->> 'pw', CHR(160), 1), ',', '.') as engine_power,
					(data -> 'attr') ->> 'tr' as gearbox,
					replace(split_part(((data -> 'attr') ->> 'ml'), CHR(160), 1), ',', '') as mileage,
					(data -> 'attr') ->> 'fr' as first_registration,
					data ->> 'category' as category,
					-- replace(replace(((data -> 'price') ->> 'grossAmount'), '.', ''), ',', '.') as price,
					((data -> 'price') ->> 'grossAmount') as price,
					array[]::text[] as equipment,
					data ->> 'url' as url,
					array[(data -> 'previewImage') ->> 'src'] as images,
					data
			from	"L0_freeze_mobile_de"
		)
		select	d.id,
				d.portal_id,
				d.scraped,
				d.car_id,
				d.unique_name,
				d.vin,
				d.title,
				d.brand,
				d.model,
				d.body_work,
				d.drive,
				fm.attribute_normalized_value as fuel,
				d.engine_capacity::numeric as engine_capacity,
				d.engine_power::numeric as engine_power,
				d.gearbox,
				d.mileage::numeric as mileage,
				d.first_registration,
				(case split_part(d.first_registration, '/', 2) when '' then null else split_part(d.first_registration, '/', 2) end)::int as year,
				d.category,
				d.price::numeric as price,
				d.equipment,
				d.url,
				d.images,
				d.data
		from 	data d
				left join attribute_map fm on fm.portal_id = d.portal_id and fm.attribute_name = 'fuel' and fm.attribute_value = d.fuel;
	END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE PROCEDURE index_cars
()
SET search_path FROM CURRENT
AS $$
	BEGIN
		DELETE FROM "L1_cars_search";
		
		INSERT INTO "L1_cars_search"
		(
			id, 
			portal_id,
			car_id,
			scraped,
			mileage,
			year,
			price,
			vector
		)
		select 	id,
				portal_id,
				car_id,
				scraped,
				mileage,
				year,
				price,
				to_tsvector(
					'english', 
					unaccent(
						coalesce(brand, '') 
						|| 
						' ' 
						|| 
						coalesce(model, '') 
						|| 
						' ' 
						|| 
						coalesce(body_work, '') 
						|| 
						' ' 
						|| 
						coalesce(fuel, '') 
						|| 
						' ' 
						|| 
						coalesce(drive, '') 
						|| 
						' '
						|| 
						coalesce(gearbox, '')
						||
						' '
						||
						coalesce(title, '')
					)
				) as vector
		from 	"L1_cars";
	END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION find_cars
(_query text, _year numeric = null, _mileage numeric = null)
RETURNS SETOF "L1_cars"
SET search_path FROM CURRENT
AS $$
	DECLARE _ts_query tsquery = null;
	BEGIN
		_query := unaccent(_query);
		_query := trim(regexp_replace(_query, '\s+', ' ', 'g'));
		_query := replace(_query, '&', '');
		_query := replace(_query, ' ', ' & ');
		_ts_query := to_tsquery('english', _query);

		RAISE NOTICE 'Query: %', _query;
	
		RETURN 	QUERY 
		with
		data as (
			select 	ntile(4) over(order by c.price) as quartile,
					c.id,
					c.portal_id,
					c.scraped,
					c.car_id,
					c.unique_name,
					c.vin,
					c.title,
					c.brand,
					c.model,
					c.body_work,
					c.drive,
					c.fuel,
					c.engine_capacity,
					c.engine_power,
					c.gearbox,
					c.mileage,
					c.first_registration,
					c.year,
					c.category,
					c.price,
					c.equipment,
					c.url,
					c.images,
					c.data
			from 	"L1_cars_search" cs
					inner join "L1_cars" c on cs.id = c.id and cs.portal_id = c.portal_id
			where 	cs.vector @@ _ts_query
					and
					(
						_year is null
						or
						cs.year between (_year - 1) and (_year + 1)
					)
					and
					(
						_mileage is null
						or 
						cs.mileage between (_mileage * 0.9) and (_mileage * 1.1)
					)
		)
		, data_q as (
			select 	d.quartile, 
					max(d.price) as break
			from	data d
			where	d.quartile in (1,3)
			group by  d.quartile
		)
		, data_qq as (
			select 	q1.break - (q3.break - q1.break) * 1.5 as min_price,
					q3.break + (q3.break - q1.break) * 1.5 as max_price
			from 	data_q q1, data_q q3
			where	q1.quartile = 1 and q3.quartile = 3
		)
		select 	c.id,
				c.portal_id,
				c.scraped,
				c.car_id,
				c.unique_name,
				c.vin,
				c.title,
				c.brand,
				c.model,
				c.body_work,
				c.drive,
				c.fuel,
				c.engine_capacity,
				c.engine_power,
				c.gearbox,
				c.mileage,
				c.first_registration,
				c.year,
				c.category,
				c.price,
				c.equipment,
				c.url,
				c.images,
				c.data
		from 	data c, data_qq q
		where	c.price between q.min_price and q.max_price;
	END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION find_cars
(_query text, _from_year numeric, _to_year numeric, _from_mileage numeric, _to_mileage numeric)
RETURNS SETOF "L1_cars"
SET search_path FROM CURRENT
AS $$
	DECLARE _ts_query tsquery = null;
	BEGIN
		_query := unaccent(_query);
		_query := trim(regexp_replace(_query, '\s+', ' ', 'g'));
		_query := replace(_query, '&', '');
		_query := replace(_query, ' ', ' & ');
		_ts_query := to_tsquery('english', _query);

		RAISE NOTICE 'Query: %', _query;
	
		RETURN 	QUERY 
		with
		data as (
			select 	ntile(4) over(order by c.price) as quartile,
					c.id,
					c.portal_id,
					c.scraped,
					c.car_id,
					c.unique_name,
					c.vin,
					c.title,
					c.brand,
					c.model,
					c.body_work,
					c.drive,
					c.fuel,
					c.engine_capacity,
					c.engine_power,
					c.gearbox,
					c.mileage,
					c.first_registration,
					c.year,
					c.category,
					c.price,
					c.equipment,
					c.url,
					c.images,
					c.data
			from 	"L1_cars_search" cs
					inner join "L1_cars" c on cs.id = c.id and cs.portal_id = c.portal_id
			where 	cs.vector @@ _ts_query
					and
					(
						cs.year >= _from_year
						and
						cs.year <= _to_year
					)
					and
					(
						cs.mileage >= _from_mileage
						and
						cs.mileage <= _to_mileage
					)
		)
		, data_q as (
			select 	d.quartile, 
					max(d.price) as break
			from	data d
			where	d.quartile in (1,3)
			group by  d.quartile
		)
		, data_qq as (
			select 	q1.break - (q3.break - q1.break) * 1.5 as min_price,
					q3.break + (q3.break - q1.break) * 1.5 as max_price
			from 	data_q q1, data_q q3
			where	q1.quartile = 1 and q3.quartile = 3
		)
		select 	c.id,
				c.portal_id,
				c.scraped,
				c.car_id,
				c.unique_name,
				c.vin,
				c.title,
				c.brand,
				c.model,
				c.body_work,
				c.drive,
				c.fuel,
				c.engine_capacity,
				c.engine_power,
				c.gearbox,
				c.mileage,
				c.first_registration,
				c.year,
				c.category,
				c.price,
				c.equipment,
				c.url,
				c.images,
				c.data
		from 	data c, data_qq q
		where	c.price between q.min_price and q.max_price;
	END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE PROCEDURE index_autoscout24_com
()
SET search_path FROM CURRENT
AS $$
	BEGIN
		call freeze_autoscout24_com();
		call normalize_autoscout24_com();
		call index_cars(); 
	END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE PROCEDURE index_mobile_de
()
SET search_path FROM CURRENT
AS $$
	BEGIN
		call freeze_mobile_de(); 
		call normalize_mobile_de();
		call index_cars(); 
	END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE PROCEDURE process_all
()
SET search_path FROM CURRENT
AS $$
	BEGIN
		call freeze_autobazar_eu();
		call freeze_autoscout24_com();
		call freeze_mobile_de();

		call normalize_autobazar_eu();
		call normalize_autoscout24_com();
		call normalize_mobile_de();

		call index_cars();
	END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION find_cars_stats
(_query text, _year numeric = null, _mileage numeric = null)
RETURNS JSONB 
SET search_path FROM CURRENT
AS $$
DECLARE _stats JSONB DEFAULT NULL;
BEGIN
	with
	cars as (
		select 	*
		from 	find_cars(_query, _year, _mileage)
	)
	, overall_stats as (
		select 	avg(price) as avg_price, 
				min(price) as min_price, 
				max(price) as max_price, 
				count(*) as total_count
		from	cars
	)
	, _portal_stats as (
		select 	p.portal_url,
				avg(price) as avg_price, 
				min(price) as min_price, 
				max(price) as max_price, 
				count(*) as total_count
		from	cars c
				inner join portal p on c.portal_id = p.portal_id
		group by p.portal_url
	)
	, portal_stats as (
		select 	jsonb_agg(
					jsonb_build_object( 
						'portal_url', portal_url,
						'avg_price', round(avg_price), 
						'min_price', round(min_price), 
						'max_price', round(max_price), 
						'total_count', total_count
					)
				) as portals
		from	_portal_stats
	)
	, _top_cars as (
		select	p.portal_url,
				c.scraped,
				c.vin,
				c.title,
				c.brand,
				c.model,
				c.body_work,
				c.drive,
				c.fuel,
				c.engine_capacity,
				c.engine_power,
				c.gearbox,
				c.mileage,
				c.first_registration,
				c.year,
				c.category,
				c.price,
				c.url,
				c.images
		from 	cars c
				inner join portal p on c.portal_id = p.portal_id
		order by c.scraped desc
		limit	10
	)
	, top_cars as (
		select 	jsonb_agg(to_jsonb(tc)) as cars
		from	_top_cars tc
	)
	select	jsonb_build_object(
				'stats', jsonb_build_object(
					'avg_price', round(os.avg_price),
					'min_price', round(os.min_price),
					'max_price', round(os.max_price),
					'total_count', os.total_count,
					'portals', ps.portals
				),
				'cars', tc.cars
			) as stats
	into 	_stats
	from	overall_stats os, portal_stats ps, top_cars tc;

	RETURN _stats;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION find_cars_stats
(_query text, _from_year numeric, _to_year numeric, _from_mileage numeric, _to_mileage numeric)
RETURNS JSONB 
SET search_path FROM CURRENT
AS $$
DECLARE _stats JSONB DEFAULT NULL;
BEGIN
	with
	cars as (
		select 	*
		from 	find_cars(_query, _from_year, _to_year, _from_mileage, _to_mileage)
	)
	, overall_stats as (
		select 	avg(price) as avg_price, 
				min(price) as min_price, 
				max(price) as max_price, 
				count(*) as total_count
		from	cars
	)
	, _portal_stats as (
		select 	p.portal_url,
				avg(price) as avg_price, 
				min(price) as min_price, 
				max(price) as max_price, 
				count(*) as total_count
		from	cars c
				inner join portal p on c.portal_id = p.portal_id
		group by p.portal_url
	)
	, portal_stats as (
		select 	jsonb_agg(
					jsonb_build_object( 
						'portal_url', portal_url,
						'avg_price', round(avg_price), 
						'min_price', round(min_price), 
						'max_price', round(max_price), 
						'total_count', total_count
					)
				) as portals
		from	_portal_stats
	)
	, _top_cars as (
		select	p.portal_url,
				c.scraped,
				c.vin,
				c.title,
				c.brand,
				c.model,
				c.body_work,
				c.drive,
				c.fuel,
				c.engine_capacity,
				c.engine_power,
				c.gearbox,
				c.mileage,
				c.first_registration,
				c.year,
				c.category,
				c.price,
				c.url,
				c.images
		from 	cars c
				inner join portal p on c.portal_id = p.portal_id
		order by c.scraped desc
		limit	10
	)
	, top_cars as (
		select 	jsonb_agg(to_jsonb(tc)) as cars
		from	_top_cars tc
	)
	select	jsonb_build_object(
				'stats', jsonb_build_object(
					'avg_price', round(os.avg_price),
					'min_price', round(os.min_price),
					'max_price', round(os.max_price),
					'total_count', os.total_count,
					'portals', ps.portals
				),
				'cars', tc.cars
			) as stats
	into 	_stats
	from	overall_stats os, portal_stats ps, top_cars tc;

	RETURN _stats;
END;
$$ LANGUAGE plpgsql;