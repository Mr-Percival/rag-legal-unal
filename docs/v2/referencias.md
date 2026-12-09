# Referencias de parsing y chunking

## Unstructured

Separa la extracción de elementos (`partition`) del chunking. La estrategia `by_title` usa los límites de sección y las unidades demasiado grandes se subdividen. Su API admite archivos directamente en multipart.

- [Flujo de ingesta: enumeración, filtrado, extracción y chunking](https://docs.unstructured.io/open-source/ingestion/overview)
- [Documentación de chunking](https://docs.unstructured.io/open-source/core-functionality/chunking)
- [Parser HTML](https://github.com/Unstructured-IO/unstructured/blob/main/unstructured/partition/html/partition.py)
- [Chunking por títulos](https://github.com/Unstructured-IO/unstructured/blob/main/unstructured/chunking/title.py)
- [API de archivos](https://github.com/Unstructured-IO/unstructured-api)
- [Blog: estrategias de chunking para RAG](https://unstructured.io/blog/chunking-for-rag-best-practices)

## Docling

Convierte el documento a una representación estructurada. Su `HybridChunker` parte del chunking jerárquico y ajusta tamaños según tokens. También permite exportar Markdown y usar un chunker propio.

- [Repositorio](https://github.com/docling-project/docling)
- [Documentación de chunking](https://docling-project.github.io/docling/concepts/chunking/)
- [Implementación de HybridChunker](https://github.com/docling-project/docling-core/blob/main/docling_core/transforms/chunker/hybrid_chunker.py)

## Haystack

Ofrece componentes separados para convertir HTML, limpiar documentos y dividir texto. `HTMLToDocument` acepta archivos o bytes y permite adjuntar metadata. El orden y las reglas concretas se configuran en el pipeline.

- [HTMLToDocument](https://docs.haystack.deepset.ai/docs/htmltodocument)
- [Código del conversor HTML](https://github.com/deepset-ai/haystack/blob/main/haystack/components/converters/html.py)
- [DocumentCleaner](https://docs.haystack.deepset.ai/docs/documentcleaner)
- [DocumentSplitter](https://docs.haystack.deepset.ai/docs/documentsplitter)

## Onyx

Aplicación RAG con una implementación de ingesta e indexación. Su chunker recibe secciones procesadas y conserva metadata del documento. El pipeline incluye detección de cambios y etapas posteriores de embeddings e indexación.

- [Repositorio](https://github.com/onyx-dot-app/onyx)
- [Pipeline de indexación](https://github.com/onyx-dot-app/onyx/blob/main/backend/onyx/indexing/indexing_pipeline.py)
- [Chunker](https://github.com/onyx-dot-app/onyx/blob/main/backend/onyx/indexing/chunker.py)

## Aplicación al corpus UNAL

Usar el HTML original como fuente, extraer bloques del contenido normativo, limpiarlos conservando estructura y guardar esa representación antes de aplicar chunking por artículos y parágrafos. Comparar esa estrategia con una división recursiva de referencia sobre un conjunto de documentos y preguntas. Registrar parser, configuración, estrategia y versiones para reproducir los resultados.
