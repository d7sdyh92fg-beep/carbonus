DO $migration$
DECLARE f record; original text; updated text; changed integer := 0;
BEGIN
  FOR f IN SELECT p.oid FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace WHERE n.nspname = 'public' AND p.proname = 'create_reservation' LOOP
    original := pg_get_functiondef(f.oid);
    updated := replace(original, 'p_delivery_fee IS NULL OR p_delivery_fee < 0 OR p_delivery_fee > 200', 'p_delivery_fee IS NULL OR p_delivery_fee < 0 OR p_delivery_fee::text IN (''NaN'', ''Infinity'', ''-Infinity'')');
    IF updated <> original THEN EXECUTE updated; changed := changed + 1; END IF;
  END LOOP;
  IF changed <> 3 THEN RAISE EXCEPTION 'Expected to update three reservation overloads, updated %', changed; END IF;
END;
$migration$;