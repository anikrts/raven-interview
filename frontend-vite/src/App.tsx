import React, { useState, useRef, useEffect } from 'react';
import { UploadCloud, Search, FileText, CheckCircle, Edit2, ThumbsUp, ThumbsDown, Save, X, Loader2 } from 'lucide-react';
import './index.css';

// Types
interface Provenance {
  page_number: number;
  bbox: [number, number, number, number];
}

interface Confidence {
  ocr_score: number;
  semantic_similarity: number;
  overall_score: number;
}

interface QueryResult {
  query: string;
  matched_key: string;
  extracted_value: string;
  provenance: Provenance;
  confidence: Confidence;
  human_verified?: boolean;
}

const PageViewer = ({ docId, pageNum, activeProvenance }: { docId: string, pageNum: number, activeProvenance: Provenance | null }) => {
  const imgRef = useRef<HTMLImageElement>(null);
  const [imgScale, setImgScale] = useState({ x: 1, y: 1 });
  
  const handleImageLoad = () => {
    if (imgRef.current) {
      setImgScale({
        x: imgRef.current.clientWidth / imgRef.current.naturalWidth,
        y: imgRef.current.clientHeight / imgRef.current.naturalHeight
      });
    }
  };

  useEffect(() => {
    window.addEventListener('resize', handleImageLoad);
    return () => window.removeEventListener('resize', handleImageLoad);
  }, []);

  const isActive = activeProvenance?.page_number === pageNum;

  return (
    <div style={{ position: 'relative', display: 'flex', justifyContent: 'center', marginBottom: '48px', overflow: 'hidden', padding: '0 32px' }} className="animate-in">
      <div style={{ position: 'relative', display: 'inline-block' }}>
        <img 
          ref={imgRef}
          src={`/document/${docId}/page/${pageNum}`} 
          alt={`Page ${pageNum}`} 
          onLoad={handleImageLoad}
          style={{ display: 'block', maxWidth: '100%', height: 'auto', boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.75)', borderRadius: '4px' }}
        />
        
        {isActive && activeProvenance.bbox && (
          <div 
            style={{
              position: 'absolute',
              border: '3px solid #facc15',
              backgroundColor: 'rgba(250, 204, 21, 0.2)',
              left: activeProvenance.bbox[0] * imgScale.x,
              top: activeProvenance.bbox[1] * imgScale.y,
              width: (activeProvenance.bbox[2] - activeProvenance.bbox[0]) * imgScale.x,
              height: (activeProvenance.bbox[3] - activeProvenance.bbox[1]) * imgScale.y,
              boxShadow: '0 0 0 9999px rgba(0, 0, 0, 0.6)',
              borderRadius: '4px',
              pointerEvents: 'none',
              transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
              zIndex: 10
            }}
          />
        )}
      </div>
    </div>
  );
};

const QueryResultCard = ({ res, docId, activeProvenance, setActiveProvenance }: any) => {
  const [isEditing, setIsEditing] = useState(false);
  const [correctedValue, setCorrectedValue] = useState(res.extracted_value);
  const [feedbackSubmitted, setFeedbackSubmitted] = useState(false);

  const submitFeedback = async (isCorrect: boolean) => {
    try {
      await fetch('/feedback', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          document_id: docId,
          query: res.query,
          matched_key: res.matched_key,
          extracted_value: res.extracted_value,
          corrected_key: res.matched_key,
          corrected_value: isCorrect ? null : correctedValue,
          is_correct: isCorrect
        })
      });
      setFeedbackSubmitted(true);
      setIsEditing(false);
    } catch (e) {
      console.error(e);
      alert('Failed to submit feedback');
    }
  };

  return (
    <div 
      className="glass-card animate-in" 
      style={{ padding: '16px', cursor: 'pointer', borderColor: activeProvenance === res.provenance ? 'var(--accent-solid)' : undefined }}
      onClick={() => setActiveProvenance(res.provenance)}
    >
      <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginBottom: '4px' }}>
        Q: {res.query} (Pg {res.provenance.page_number})
      </div>
      
      {isEditing ? (
        <div style={{ marginBottom: '8px', display: 'flex', gap: '4px' }}>
          <input 
            type="text" 
            value={correctedValue} 
            onChange={e => setCorrectedValue(e.target.value)} 
            onClick={e => e.stopPropagation()}
            style={{ padding: '4px 8px', fontSize: '1rem', width: '100%', background: 'var(--bg-secondary)', color: 'white', border: '1px solid var(--border)' }}
            autoFocus
          />
          <button onClick={(e) => { e.stopPropagation(); submitFeedback(false); }} className="btn-primary" style={{ padding: '4px 8px' }}>
            <Save size={16} />
          </button>
          <button onClick={(e) => { e.stopPropagation(); setIsEditing(false); }} style={{ padding: '4px 8px', background: 'transparent', border: '1px solid var(--border)', color: 'white' }}>
            <X size={16} />
          </button>
        </div>
      ) : (
        <div style={{ fontSize: '1.125rem', fontWeight: 500, marginBottom: '8px' }}>
          {isEditing === false && feedbackSubmitted && correctedValue !== res.extracted_value ? correctedValue : res.extracted_value}
        </div>
      )}
      
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
          Matched: <span style={{ color: 'var(--text-primary)' }}>{res.matched_key}</span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          {res.human_verified && (
            <span style={{ fontSize: '0.70rem', background: 'var(--success)', color: 'black', padding: '2px 6px', borderRadius: '4px', fontWeight: 600 }}>
              Human Verified
            </span>
          )}
          <div style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '0.75rem', background: 'var(--success-bg)', color: 'var(--success)', padding: '2px 8px', borderRadius: '999px' }}>
            <CheckCircle size={12} />
            {Math.round(res.confidence.overall_score * 100)}%
          </div>
        </div>
      </div>

      {!feedbackSubmitted && !isEditing && (
        <div style={{ marginTop: '12px', borderTop: '1px solid var(--border)', paddingTop: '8px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Is this correct?</span>
          <div style={{ display: 'flex', gap: '8px' }}>
            <button onClick={(e) => { e.stopPropagation(); submitFeedback(true); }} style={{ background: 'transparent', border: 'none', cursor: 'pointer', color: 'var(--success)' }} title="Correct">
              <ThumbsUp size={16} />
            </button>
            <button onClick={(e) => { e.stopPropagation(); setIsEditing(true); }} style={{ background: 'transparent', border: 'none', cursor: 'pointer', color: 'var(--text-secondary)' }} title="Edit">
              <Edit2 size={16} />
            </button>
          </div>
        </div>
      )}
      {feedbackSubmitted && (
        <div style={{ marginTop: '12px', borderTop: '1px solid var(--border)', paddingTop: '8px', fontSize: '0.75rem', color: 'var(--success)', textAlign: 'center' }}>
          Feedback saved. Thank you!
        </div>
      )}
    </div>
  );
};

export default function App() {
  const [file, setFile] = useState<File | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [docId, setDocId] = useState<string | null>(null);
  const [pageCount, setPageCount] = useState<number>(0);
  
  const [query, setQuery] = useState('');
  const [isQuerying, setIsQuerying] = useState(false);
  const [results, setResults] = useState<QueryResult[]>([]);
  
  const [activeProvenance, setActiveProvenance] = useState<Provenance | null>(null);
  const pageRefs = useRef<(HTMLDivElement | null)[]>([]);

  useEffect(() => {
    if (activeProvenance && pageRefs.current[activeProvenance.page_number - 1]) {
      pageRefs.current[activeProvenance.page_number - 1]?.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  }, [activeProvenance]);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!e.target.files?.[0]) return;
    const selected = e.target.files[0];
    setFile(selected);
    setIsUploading(true);
    setResults([]);
    setActiveProvenance(null);
    
    const formData = new FormData();
    formData.append('file', selected);
    
    try {
      const res = await fetch('/extract', {
        method: 'POST',
        body: formData
      });
      const data = await res.json();
      if (data.status === 'success') {
        setDocId(data.filename);
        setPageCount(data.page_count);
        pageRefs.current = new Array(data.page_count).fill(null);
      }
    } catch (err) {
      console.error(err);
      alert("Failed to upload document");
    } finally {
      setIsUploading(false);
    }
  };

  const handleQuery = async () => {
    if (!docId || !query.trim()) return;
    setIsQuerying(true);
    
    const formData = new FormData();
    formData.append('document_id', docId);
    formData.append('queries', query);
    
    try {
      const res = await fetch('/query', {
        method: 'POST',
        body: formData
      });
      const data = await res.json();
      setResults(data.results);
      if (data.results.length > 0 && data.results[0].provenance) {
        setActiveProvenance(data.results[0].provenance);
      }
    } catch (err) {
      console.error(err);
      alert("Failed to query document");
    } finally {
      setIsQuerying(false);
    }
  };

  return (
    <div style={{ display: 'flex', width: '100%', height: '100%' }}>
      
      {/* Sidebar */}
      <div className="glass-panel" style={{ width: '400px', display: 'flex', flexDirection: 'column', padding: '24px', overflowY: 'auto', zIndex: 20 }}>
        
        <h2 style={{ fontSize: '1.25rem', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '32px' }}>
          <FileText size={24} color="var(--accent-solid)" />
          Extraction Engine
        </h2>

        {/* Upload Section */}
        <div style={{ marginBottom: '32px' }}>
          <label 
            className="glass-card" 
            style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', padding: '32px 16px', cursor: 'pointer', borderStyle: 'dashed' }}
          >
            {isUploading ? (
              <Loader2 size={32} color="var(--accent-solid)" className="animate-spin" style={{ marginBottom: '16px' }} />
            ) : (
              <UploadCloud size={32} color={file ? "var(--success)" : "var(--accent-solid)"} style={{ marginBottom: '16px' }} />
            )}
            <span style={{ fontWeight: 500, marginBottom: '8px' }}>
              {isUploading ? "Extracting Entities (This takes a moment)..." : file ? file.name : "Upload Datasheet (PDF)"}
            </span>
            <span style={{ fontSize: '0.875rem', color: 'var(--text-secondary)' }}>Click or drag and drop</span>
            <input type="file" accept=".pdf" style={{ display: 'none' }} onChange={handleUpload} disabled={isUploading} />
          </label>
        </div>

        {/* Query Section */}
        {docId && (
          <div className="animate-in" style={{ display: 'flex', flexDirection: 'column', gap: '16px', flex: 1 }}>
            <h3 style={{ fontSize: '1rem', fontWeight: 500, margin: 0, color: 'var(--text-secondary)' }}>Query Fields</h3>
            <div style={{ display: 'flex', gap: '8px' }}>
              <input 
                type="text" 
                placeholder="e.g. Operating Temperature, Voltage" 
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && handleQuery()}
              />
              <button className="btn-primary" onClick={handleQuery} disabled={isQuerying} style={{ padding: '12px', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <Search size={20} />
              </button>
            </div>

            {/* Results List */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', marginTop: '16px' }}>
              {results.map((res, i) => (
                <QueryResultCard 
                  key={i} 
                  res={res} 
                  docId={docId} 
                  activeProvenance={activeProvenance} 
                  setActiveProvenance={setActiveProvenance} 
                />
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Main Content (PDF Viewer) */}
      <div style={{ flex: 1, backgroundColor: '#0e1116', position: 'relative', display: 'flex', flexDirection: 'column', overflowY: 'auto' }}>
        
        {!docId ? (
          <div style={{ color: 'var(--text-secondary)', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100%', gap: '16px' }}>
            <Search size={48} opacity={0.2} />
            <p>Upload a document and query to view provenance overlays.</p>
          </div>
        ) : (
          <div style={{ padding: '48px 0', display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
            {Array.from({ length: pageCount }).map((_, idx) => {
              const pageNum = idx + 1;
              return (
                <div 
                  key={pageNum} 
                  ref={el => pageRefs.current[idx] = el}
                  style={{ width: '100%', scrollMarginTop: '48px' }}
                >
                  <PageViewer 
                    docId={docId} 
                    pageNum={pageNum} 
                    activeProvenance={activeProvenance} 
                  />
                </div>
              );
            })}
          </div>
        )}
      </div>

    </div>
  );
}
