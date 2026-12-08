-- Script opcional de verificación / creación del bucket privado en Supabase Storage
-- Ejecútalo en el SQL Editor de Supabase si deseas crear el bucket por SQL:

INSERT INTO storage.buckets (id, name, public)
VALUES ('expedientes-obra', 'expedientes-obra', false)
ON CONFLICT (id) DO NOTHING;
