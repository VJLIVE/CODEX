'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';

interface AnalysisStatus {
  step: 'ingest' | 'profile' | 'symbols' | 'semantic' | 'complete' | 'error';
  status: 'started' | 'completed' | 'success' | 'failed';
  repo_id?: string;
  files_ingested?: number;
  profile?: any;
  symbols_indexed?: number;
  semantic_chunks?: number;
  message?: string;
  error?: string;
}

export default function Home() {
  const router = useRouter();
  const [repoUrl, setRepoUrl] = useState('');
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [statusUpdates, setStatusUpdates] = useState<AnalysisStatus[]>([]);

  const analyzeRepo = async () => {
    if (!repoUrl) return;

    setIsAnalyzing(true);
    setStatusUpdates([]);

    const formData = new FormData();
    formData.append('repo_url', repoUrl);

    try {
      const response = await fetch('http://localhost:8000/analyze', {
        method: 'POST',
        body: formData,
      });

      const reader = response.body?.getReader();
      const decoder = new TextDecoder();

      if (!reader) return;

      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value, { stream: true });
        buffer += chunk;

        const lines = buffer.split('\n');
        buffer = lines.pop() || ''; // Keep the last incomplete line in buffer

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const jsonData = line.slice(6).trim();
            if (jsonData) {
              try {
                const update = JSON.parse(jsonData);
                console.log('Status update:', update);
                setStatusUpdates((prev) => [...prev, update]);
                
                // Redirect to chat when complete
                if (update.step === 'complete' && update.status === 'success' && update.repo_id) {
                  router.push(`/chat?repoId=${update.repo_id}`);
                }
              } catch (e) {
                console.error('Failed to parse:', jsonData, e);
              }
            }
          }
        }
      }
    } catch (error) {
      console.error('Error analyzing repo:', error);
    } finally {
      setIsAnalyzing(false);
    }
  };

  const getStepIcon = (step: string, status: string) => {
    if (status === 'started') return '⏳';
    if (status === 'completed' || status === 'success') return '✅';
    if (status === 'failed') return '❌';
    return '⏸️';
  };

  const getStepLabel = (step: string) => {
    switch (step) {
      case 'ingest': return 'Ingesting Repository';
      case 'profile': return 'Building Project Profile';
      case 'symbols': return 'Building Symbol Index';
      case 'semantic': return 'Building Semantic Index';
      case 'complete': return 'Analysis Complete';
      case 'error': return 'Error';
      default: return step;
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-blue-900 to-gray-900">
      {/* Main Content with Blur Effect */}
      <div className={`transition-all duration-300 ${isAnalyzing ? 'blur-sm pointer-events-none' : ''}`}>
        <div className="max-w-5xl mx-auto px-6 py-16">
          {/* Header */}
          <div className="text-center mb-12">
            <h1 className="text-5xl font-bold text-white mb-4">
              🔍 Repository Analyzer
            </h1>
            <p className="text-xl text-gray-300">
              Analyze any GitHub repository with AI-powered insights
            </p>
          </div>

          {/* Input Section */}
          <div className="bg-white/10 backdrop-blur-lg rounded-2xl p-8 shadow-2xl border border-white/20">
            <div className="mb-6">
              <label className="block text-sm font-medium text-gray-200 mb-3">
                GitHub Repository URL
              </label>
              <input
                type="text"
                value={repoUrl}
                onChange={(e) => setRepoUrl(e.target.value)}
                placeholder="https://github.com/username/repository"
                className="w-full px-6 py-4 bg-white/20 backdrop-blur text-white placeholder-gray-400 rounded-xl border border-white/30 focus:ring-2 focus:ring-blue-400 focus:border-transparent outline-none transition-all"
                disabled={isAnalyzing}
              />
            </div>

            <button
              onClick={analyzeRepo}
              disabled={isAnalyzing || !repoUrl}
              className="w-full px-8 py-4 bg-gradient-to-r from-blue-500 to-purple-600 text-white font-semibold rounded-xl hover:from-blue-600 hover:to-purple-700 disabled:from-gray-500 disabled:to-gray-600 disabled:cursor-not-allowed transform hover:scale-[1.02] transition-all shadow-lg"
            >
              {isAnalyzing ? '⏳ Analyzing...' : '🚀 Analyze Repository'}
            </button>
          </div>
        </div>
      </div>

      {/* Loading Overlay with Status */}
      {isAnalyzing && (
        <div className="fixed inset-0 flex flex-col items-center justify-center z-50">
          {/* Loading Spinner */}
          <div className="relative mb-8">
            <div className="w-24 h-24 border-4 border-blue-300/30 border-t-blue-500 rounded-full animate-spin"></div>
            <div className="absolute inset-0 w-24 h-24 border-4 border-purple-300/30 border-t-purple-500 rounded-full animate-spin" style={{ animationDirection: 'reverse', animationDuration: '1s' }}></div>
          </div>
          
          {/* Status Text */}
          <div className="text-center max-w-3xl px-6">
            {statusUpdates.length > 0 ? (
              (() => {
                const latest = statusUpdates[statusUpdates.length - 1];
                const parts = [getStepLabel(latest.step)];
                
                if (latest.files_ingested) {
                  parts.push(`📁 ${latest.files_ingested} files`);
                }
                if (latest.symbols_indexed) {
                  parts.push(`🔤 ${latest.symbols_indexed} symbols`);
                }
                if (latest.semantic_chunks) {
                  parts.push(`🧠 ${latest.semantic_chunks} chunks`);
                }
                if (latest.message) {
                  parts.push(latest.message);
                }
                
                return (
                  <p className="text-2xl font-bold text-white drop-shadow-lg">
                    {getStepIcon(latest.step, latest.status)} {parts.join(' • ')}
                  </p>
                );
              })()
            ) : (
              <p className="text-2xl font-bold text-white drop-shadow-lg">
                🚀 Initializing analysis...
              </p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
