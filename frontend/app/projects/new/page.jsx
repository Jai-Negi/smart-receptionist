'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { auth } from '@/lib/firebase';

export default function CreateProject() {
  const [loading, setLoading] = useState(true);
  const router = useRouter();

  useEffect(() => {
    const unsubscribe = auth.onAuthStateChanged((authUser) => {
      if (!authUser) {
        // Keep the spinner up until the redirect happens.
        router.push('/auth/login');
        return;
      }
      setLoading(false);
    });

    return unsubscribe;
  }, [router]);

  if (loading) {
    return (
      <div className="loading-page">
        <div className="spinner"></div>
      </div>
    );
  }

  return (
    <div className="create-project-page">
      <header className="page-header">
        <div className="header-container">
          <Link href="/dashboard" className="back-link">
            ← Back to Dashboard
          </Link>
          <h1>Create New Project</h1>
        </div>
      </header>

      <main className="page-content">
        <div className="content-container">
          <div className="form-container">
            <div className="form-header">
              <h2>Uploads are coming soon</h2>
              <p>
                You can&apos;t upload a PDF from the app yet. We&apos;re rebuilding uploads so
                documents are processed safely on our server.
              </p>
            </div>
          </div>
        </div>
      </main>

      <style jsx>{`
        .loading-page {
          min-height: 100vh;
          display: flex;
          align-items: center;
          justify-content: center;
          background: linear-gradient(180deg, #1a1a1e 0%, #252529 100%);
        }

        .spinner {
          width: 40px;
          height: 40px;
          border: 3px solid rgba(255, 255, 255, 0.1);
          border-top-color: var(--color-primary-500);
          border-radius: 50%;
          animation: spin 1s linear infinite;
        }

        .create-project-page {
          min-height: 100vh;
          background: linear-gradient(180deg, #1a1a1e 0%, #252529 100%);
          color: white;
        }

        .page-header {
          background: rgba(255, 255, 255, 0.05);
          backdrop-filter: blur(10px);
          border-bottom: 1px solid rgba(255, 255, 255, 0.1);
          padding: var(--spacing-6) 0;
        }

        .header-container {
          max-width: 1200px;
          margin: 0 auto;
          padding: 0 var(--spacing-4);
        }

        .back-link {
          display: inline-block;
          color: #64d3ff;
          text-decoration: none;
          font-weight: 500;
          font-size: 0.95rem;
          margin-bottom: var(--spacing-3);
          transition: color 0.2s;
        }

        .back-link:hover {
          color: #00d4ff;
        }

        .page-header h1 {
          font-size: 1.875rem;
          margin: 0;
        }

        .page-content {
          padding: var(--spacing-12) 0;
          min-height: calc(100vh - 100px);
        }

        .content-container {
          max-width: 600px;
          margin: 0 auto;
          padding: 0 var(--spacing-4);
        }

        .form-container {
          background: rgba(255, 255, 255, 0.02);
          border: 1px solid rgba(255, 255, 255, 0.1);
          border-radius: var(--radius-lg);
          padding: var(--spacing-8);
        }

        .form-header {
          margin-bottom: var(--spacing-8);
          text-align: center;
        }

        .form-header h2 {
          font-size: 1.75rem;
          margin-bottom: var(--spacing-2);
        }

        .form-header p {
          color: #b0b0b8;
          font-size: 1rem;
          margin: 0;
        }

        @keyframes spin {
          to {
            transform: rotate(360deg);
          }
        }

        @media (max-width: 768px) {
          .page-header h1 {
            font-size: 1.5rem;
          }

          .form-container {
            padding: var(--spacing-6);
          }

          .form-header h2 {
            font-size: 1.5rem;
          }
        }
      `}</style>
    </div>
  );
}
