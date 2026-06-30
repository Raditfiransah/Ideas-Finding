import React from 'react';
import { MessageSquare, ThumbsUp } from 'lucide-react';

export default function CrossDiscussion({ sessionDetail, timelineEvents }) {
  if (!sessionDetail) return null;

  return (
    <div className="stage-view">
      <h3 className="stage-title">Cross Discussion & Debate</h3>

      {timelineEvents.length > 0 ? (
        <div className="discussion-thread">
          {timelineEvents.map((evt, idx) => (
            <div key={evt.id || idx} className="discussion-post">
              <div className="discussion-avatar" style={{
                background: evt.event_type === 'fusion' ? '#d97757' : '#6a9bcc'
              }}>
                {evt.actor?.charAt(0) || '?'}
              </div>
              <div className="discussion-body">
                <div className="discussion-header">
                  <span className="discussion-actor">{evt.actor}</span>
                  <span className="discussion-round">Round {evt.round_number}</span>
                  {evt.event_type === 'fusion' && <span className="discussion-badge">Fusion</span>}
                </div>
                <p className="discussion-content">{evt.content}</p>
                <div className="discussion-footer">
                  <span className="discussion-votes">
                    <ThumbsUp size={12} /> {evt.votes || 0}
                  </span>
                </div>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="stage-empty">
          <p>Belum ada diskusi kritik antar agent yang terekam.</p>
        </div>
      )}
    </div>
  );
}
