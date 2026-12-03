CREATE OR REPLACE FUNCTION public.get_blocked_dates(p_start date, p_end date, p_car_id text DEFAULT NULL)
RETURNS TABLE(car_id text, blocked_date date)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path TO 'public'
AS $$
  SELECT b.car_id, b.blocked_date FROM public.car_blocked_dates b
  WHERE b.deleted_at IS NULL
    AND (p_car_id IS NULL OR b.car_id = p_car_id)
    AND (p_start IS NULL OR b.blocked_date >= p_start)
    AND (p_end IS NULL OR b.blocked_date <= p_end);
$$;
GRANT EXECUTE ON FUNCTION public.get_blocked_dates(date, date, text) TO anon, authenticated, service_role;

DO $$
DECLARE r record; v text;
BEGIN
  FOR r IN SELECT p.oid FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
           WHERE n.nspname='public' AND p.proname='create_reservation' LOOP
    v := pg_get_functiondef(r.oid);
    IF position('AND deleted_at IS NULL AND blocked_date' in v) = 0 THEN
      v := replace(v, 'AND blocked_date BETWEEN p_start_date AND p_end_date;',
                      'AND deleted_at IS NULL AND blocked_date BETWEEN p_start_date AND p_end_date;');
      EXECUTE v;
    END IF;
  END LOOP;
END $$;