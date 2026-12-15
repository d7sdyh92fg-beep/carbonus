DO $migration$
DECLARE f record; original text; updated text;
BEGIN
  FOR f IN SELECT p.oid FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace WHERE n.nspname = 'public' AND p.proname = 'create_reservation' LOOP
    original := pg_get_functiondef(f.oid);
    updated := replace(original, 'status IN (''paid'',''pending'',''requested'',''picked_up'',''awaiting_payment'')', 'status IN (''paid'',''pending'',''requested'',''picked_up'',''awaiting_payment'',''needs_resolution'')');
    IF updated <> original THEN EXECUTE updated; END IF;
  END LOOP;
END;
$migration$;