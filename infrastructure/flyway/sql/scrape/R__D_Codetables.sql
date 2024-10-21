INSERT INTO portal
(portal_id, portal_name, portal_url, portal_table_suffix) 
VALUES 
('a1ed835b-9099-44b5-9cb7-894c0b11e26e'::UUID, 'Autobazar.eu', 'https://www.autobazar.eu', 'autobazar_eu'),
('00e9256b-1e3a-4b94-a7af-52fb12a67e6f'::UUID, 'AutoScout24.com', 'https://www.autoscout24.com', 'autoscout24_com'),
('d8a8910b-e2ab-4f7e-9588-0223a3847723'::UUID, 'Mobile.de', 'https://www.mobile.de', 'mobile_de')
ON CONFLICT (portal_id) DO 
UPDATE 
SET 
portal_id = EXCLUDED.portal_id, 
portal_name = EXCLUDED.portal_name,
portal_url = EXCLUDED.portal_url,
portal_table_suffix = EXCLUDED.portal_table_suffix;

TRUNCATE TABLE attribute_map;

INSERT INTO attribute_map
(attribute_name, attribute_value, portal_id, attribute_normalized_value) 
VALUES 
('fuel', null, 'a1ed835b-9099-44b5-9cb7-894c0b11e26e'::UUID, null),
('fuel', null, '00e9256b-1e3a-4b94-a7af-52fb12a67e6f'::UUID, null),
('fuel', '- Fuel type', '00e9256b-1e3a-4b94-a7af-52fb12a67e6f'::UUID, null),
('fuel', null, 'd8a8910b-e2ab-4f7e-9588-0223a3847723'::UUID, null),

('fuel', 'Bioetanol', 'a1ed835b-9099-44b5-9cb7-894c0b11e26e'::UUID, 'Bioetanol'),
('fuel', 'Ethanol', '00e9256b-1e3a-4b94-a7af-52fb12a67e6f'::UUID, 'Bioetanol'),
('fuel', 'Ethanol (FFV, E85, etc.)', 'd8a8910b-e2ab-4f7e-9588-0223a3847723'::UUID, 'Bioetanol'),

('fuel', 'Elektromotor', 'a1ed835b-9099-44b5-9cb7-894c0b11e26e'::UUID, 'Elektromotor'),
('fuel', 'Electric motor', 'a1ed835b-9099-44b5-9cb7-894c0b11e26e'::UUID, 'Elektromotor'),
('fuel', 'Electric', '00e9256b-1e3a-4b94-a7af-52fb12a67e6f'::UUID, 'Elektromotor'),
('fuel', 'Electric', 'd8a8910b-e2ab-4f7e-9588-0223a3847723'::UUID, 'Elektromotor'),

('fuel', 'Petrol', 'a1ed835b-9099-44b5-9cb7-894c0b11e26e'::UUID, 'Benzín'),
('fuel', 'Benzín', 'a1ed835b-9099-44b5-9cb7-894c0b11e26e'::UUID, 'Benzín'),
('fuel', 'Gasoline', '00e9256b-1e3a-4b94-a7af-52fb12a67e6f'::UUID, 'Benzín'),
('fuel', 'Petrol', 'd8a8910b-e2ab-4f7e-9588-0223a3847723'::UUID, 'Benzín'),

('fuel', 'Diesel', 'a1ed835b-9099-44b5-9cb7-894c0b11e26e'::UUID, 'Diesel'),
('fuel', 'Diesel', '00e9256b-1e3a-4b94-a7af-52fb12a67e6f'::UUID, 'Diesel'),
('fuel', 'Diesel', 'd8a8910b-e2ab-4f7e-9588-0223a3847723'::UUID, 'Diesel'),

('fuel', 'Hybrid (Elektrina - diesel)', 'a1ed835b-9099-44b5-9cb7-894c0b11e26e'::UUID, 'Hybrid Diesel'),
('fuel', 'Electric/Diesel', '00e9256b-1e3a-4b94-a7af-52fb12a67e6f'::UUID, 'Hybrid Diesel'),
('fuel', 'Hybrid (diesel/electric)', 'd8a8910b-e2ab-4f7e-9588-0223a3847723'::UUID, 'Hybrid Diesel'),

('fuel', 'Hybrid (Elektrina - benzín)', 'a1ed835b-9099-44b5-9cb7-894c0b11e26e'::UUID, 'Hybrid Benzin'),
('fuel', 'Hybrid ( Electro - petrol )', 'a1ed835b-9099-44b5-9cb7-894c0b11e26e'::UUID, 'Hybrid Benzin'),
('fuel', 'Electric/Gasoline', '00e9256b-1e3a-4b94-a7af-52fb12a67e6f'::UUID, 'Hybrid Benzin'),
('fuel', 'Hybrid (petrol/electric)', 'd8a8910b-e2ab-4f7e-9588-0223a3847723'::UUID, 'Hybrid Benzin'),

('fuel', 'Plug-in hybrid', 'a1ed835b-9099-44b5-9cb7-894c0b11e26e'::UUID, 'Hybrid Plug-in'),

('fuel', 'CNG + benzín', 'a1ed835b-9099-44b5-9cb7-894c0b11e26e'::UUID, 'CNG'),
('fuel', 'CNG', '00e9256b-1e3a-4b94-a7af-52fb12a67e6f'::UUID, 'CNG'),
('fuel', 'Natural Gas', 'd8a8910b-e2ab-4f7e-9588-0223a3847723'::UUID, 'CNG'),

('fuel', 'Vodík', 'a1ed835b-9099-44b5-9cb7-894c0b11e26e'::UUID, 'Vodík'),
('fuel', 'Hydrogen', '00e9256b-1e3a-4b94-a7af-52fb12a67e6f'::UUID, 'Vodík'),
('fuel', 'Hydrogen', 'd8a8910b-e2ab-4f7e-9588-0223a3847723'::UUID, 'Vodík'),

('fuel', 'LPG + benzín', 'a1ed835b-9099-44b5-9cb7-894c0b11e26e'::UUID, 'LPG'),
('fuel', 'LPG', '00e9256b-1e3a-4b94-a7af-52fb12a67e6f'::UUID, 'LPG'),
('fuel', 'LPG', 'd8a8910b-e2ab-4f7e-9588-0223a3847723'::UUID, 'LPG'),

('fuel', 'Iné', 'a1ed835b-9099-44b5-9cb7-894c0b11e26e'::UUID, 'Iné'),
('fuel', 'Others', '00e9256b-1e3a-4b94-a7af-52fb12a67e6f'::UUID, 'Iné'),
('fuel', 'Other', 'd8a8910b-e2ab-4f7e-9588-0223a3847723'::UUID, 'Iné');