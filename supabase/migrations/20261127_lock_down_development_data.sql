-- Keep vector search scoped to a required backend identity.
CREATE OR REPLACE FUNCTION match_document_chunks (
    query_embedding vector(768),
    match_threshold float DEFAULT 0.0,
    match_count int DEFAULT 5,
    filter_document_ids uuid[] DEFAULT NULL,
    filter_user_id text DEFAULT NULL
)
RETURNS TABLE (
    id uuid,
    document_id uuid,
    content text,
    page_number int,
    chunk_index int,
    metadata jsonb,
    similarity float,
    filename text
)
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    SELECT
        dc.id,
        dc.document_id,
        dc.content,
        dc.page_number,
        dc.chunk_index,
        dc.metadata,
        1 - (dc.embedding <=> query_embedding) AS similarity,
        d.filename
    FROM document_chunks dc
    JOIN documents d ON d.id = dc.document_id
    WHERE
        d.status = 'completed'
        AND (filter_document_ids IS NULL OR dc.document_id = ANY(filter_document_ids))
        AND d.user_id = filter_user_id
        AND (1 - (dc.embedding <=> query_embedding)) >= match_threshold
    ORDER BY dc.embedding <=> query_embedding ASC
    LIMIT match_count;
END;
$$;

-- Development routes use only the server-side service role.
DROP POLICY IF EXISTS "Users can access their own documents" ON public.documents;
DROP POLICY IF EXISTS "Users can access chunks of their own documents" ON public.document_chunks;
DROP POLICY IF EXISTS "Users can access their own conversations" ON public.conversations;
DROP POLICY IF EXISTS "Users can access messages of their conversations" ON public.messages;

REVOKE ALL ON public.documents, public.document_chunks, public.conversations, public.messages
FROM PUBLIC, anon, authenticated;
REVOKE EXECUTE ON FUNCTION public.match_document_chunks(vector, double precision, integer, uuid[], text)
FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.match_document_chunks(vector, double precision, integer, uuid[], text)
TO service_role;

UPDATE storage.buckets SET public = false WHERE id = 'rag-documents';

-- This restrictive policy also prevents broad existing permissive policies from
-- exposing this bucket to non-service roles. Other buckets retain their policies.
CREATE POLICY "RAG documents require the backend service role"
ON storage.objects AS RESTRICTIVE FOR ALL TO anon, authenticated
USING (bucket_id <> 'rag-documents')
WITH CHECK (bucket_id <> 'rag-documents');
