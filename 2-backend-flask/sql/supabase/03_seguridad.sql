-- Solo para Supabase (no se monta en el docker-compose local).
-- Ejecutar DESPUÉS de ../01_schema.sql y ../02_seed.sql.

-- 1) Supabase publica el esquema "public" por su Data API (PostgREST) con la clave anónima.
--    Activando RLS sin políticas para anon/authenticated y retirando sus permisos,
--    nadie puede leer los hashes de "usuarios" ni modificar "juegos" saltándose el backend.
ALTER TABLE public.usuarios ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.juegos   ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.usuarios, public.juegos FROM anon, authenticated;
REVOKE ALL ON SEQUENCE public.usuarios_id_seq, public.juegos_id_seq FROM anon, authenticated;

-- 2) Rol de mínimo privilegio para el backend Flask (en vez del superusuario "postgres").
--    La contraseña NO está aquí: se asigna aparte (ver docs/DESPLIEGUE-CLOUD.md).
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'videojuegos_app') THEN
    CREATE ROLE videojuegos_app LOGIN NOINHERIT;
  END IF;
END $$;

GRANT USAGE ON SCHEMA public TO videojuegos_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.juegos TO videojuegos_app;
GRANT SELECT, INSERT ON public.usuarios TO videojuegos_app;     -- login y alta del admin inicial
GRANT USAGE ON SEQUENCE public.juegos_id_seq, public.usuarios_id_seq TO videojuegos_app;

DROP POLICY IF EXISTS app_juegos ON public.juegos;
CREATE POLICY app_juegos ON public.juegos
  FOR ALL TO videojuegos_app USING (true) WITH CHECK (true);
DROP POLICY IF EXISTS app_usuarios_select ON public.usuarios;
CREATE POLICY app_usuarios_select ON public.usuarios
  FOR SELECT TO videojuegos_app USING (true);
DROP POLICY IF EXISTS app_usuarios_insert ON public.usuarios;
CREATE POLICY app_usuarios_insert ON public.usuarios
  FOR INSERT TO videojuegos_app WITH CHECK (true);

-- 3) Bucket público de imágenes: lectura pública por URL; solo el backend (clave secreta) escribe.
--    Límite de 5 MB y solo tipos de imagen, igual que la validación de Flask.
INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES ('juegos-imagenes', 'juegos-imagenes', true, 5242880,
        ARRAY['image/png', 'image/jpeg', 'image/gif', 'image/webp'])
ON CONFLICT (id) DO UPDATE
  SET public = EXCLUDED.public,
      file_size_limit = EXCLUDED.file_size_limit,
      allowed_mime_types = EXCLUDED.allowed_mime_types;
