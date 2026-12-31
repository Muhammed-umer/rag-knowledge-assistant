-- Apply after the two original migrations. No existing documents are reassigned.
BEGIN;

CREATE TABLE IF NOT EXISTS public.demo_sessions (
  token_hash text PRIMARY KEY,
  user_id text NOT NULL UNIQUE CHECK (user_id LIKE 'guest\_%' ESCAPE '\'),
  uploads_used integer NOT NULL DEFAULT 0 CHECK (uploads_used BETWEEN 0 AND 1),
  questions_used integer NOT NULL DEFAULT 0 CHECK (questions_used BETWEEN 0 AND 1),
  upload_lease_until timestamptz,
  question_lease_until timestamptz,
  claimed_by text,
  expires_at timestamptz NOT NULL DEFAULT (now() + interval '30 days'),
  created_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE public.demo_sessions ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.demo_sessions FROM PUBLIC, anon, authenticated;
GRANT ALL ON public.demo_sessions TO service_role;

CREATE OR REPLACE FUNCTION public.reserve_demo_action(p_user_id text, p_action text)
RETURNS boolean LANGUAGE plpgsql SET search_path = public AS $$
DECLARE affected integer;
BEGIN
  IF p_action = 'upload' THEN
    UPDATE demo_sessions SET uploads_used = 1, upload_lease_until = now() + interval '6 minutes'
    WHERE user_id = p_user_id AND uploads_used = 0 AND claimed_by IS NULL AND expires_at > now();
  ELSIF p_action = 'question' THEN
    UPDATE demo_sessions SET questions_used = 1, question_lease_until = now() + interval '6 minutes'
    WHERE user_id = p_user_id AND questions_used = 0 AND claimed_by IS NULL AND expires_at > now();
  ELSE
    RAISE EXCEPTION 'Invalid demo action';
  END IF;
  GET DIAGNOSTICS affected = ROW_COUNT;
  RETURN affected = 1;
END;
$$;

CREATE OR REPLACE FUNCTION public.settle_demo_action(p_user_id text, p_action text, p_success boolean)
RETURNS void LANGUAGE plpgsql SET search_path = public AS $$
BEGIN
  IF p_action = 'upload' THEN
    UPDATE demo_sessions SET uploads_used = CASE WHEN p_success THEN 1 ELSE 0 END, upload_lease_until = NULL
    WHERE user_id = p_user_id AND claimed_by IS NULL AND upload_lease_until IS NOT NULL;
  ELSIF p_action = 'question' THEN
    UPDATE demo_sessions SET questions_used = CASE WHEN p_success THEN 1 ELSE 0 END, question_lease_until = NULL
    WHERE user_id = p_user_id AND claimed_by IS NULL AND question_lease_until IS NOT NULL;
  ELSE
    RAISE EXCEPTION 'Invalid demo action';
  END IF;
END;
$$;

CREATE OR REPLACE FUNCTION public.claim_demo_session(p_token_hash text, p_user_id text)
RETURNS text LANGUAGE plpgsql SET search_path = public AS $$
DECLARE guest public.demo_sessions;
BEGIN
  IF p_user_id NOT LIKE 'user\_%' ESCAPE '\' THEN
    RAISE EXCEPTION 'A verified Clerk user is required';
  END IF;
  SELECT * INTO guest FROM demo_sessions WHERE token_hash = p_token_hash FOR UPDATE;
  IF NOT FOUND OR guest.claimed_by IS NOT NULL OR guest.expires_at <= now() THEN
    RETURN 'unavailable';
  END IF;
  -- Reservation and claiming lock the same row. Never transfer data mid-request.
  -- A timed-out function cannot block account claiming indefinitely.
  IF guest.upload_lease_until > now() OR guest.question_lease_until > now() THEN
    RETURN 'busy';
  END IF;
  UPDATE documents SET user_id = p_user_id WHERE user_id = guest.user_id;
  UPDATE conversations SET user_id = p_user_id WHERE user_id = guest.user_id;
  UPDATE demo_sessions SET claimed_by = p_user_id WHERE token_hash = p_token_hash;
  RETURN 'claimed';
END;
$$;

REVOKE EXECUTE ON FUNCTION public.reserve_demo_action(text, text), public.settle_demo_action(text, text, boolean), public.claim_demo_session(text, text) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.reserve_demo_action(text, text), public.settle_demo_action(text, text, boolean), public.claim_demo_session(text, text) TO service_role;
COMMIT;
