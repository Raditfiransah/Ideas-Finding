import React from 'react';
import { Link2, Plus } from 'lucide-react';

export default function FusionView({ sessionDetail }) {
  if (!sessionDetail) return null;
  const fo = sessionDetail.final_output;
  const ideas = sessionDetail.ideas || [];

  // Find fusion candidates from final_output source_idea_ids
  const fusionIdeas = fo?.source_idea_ids 
    ? fo.source_idea_ids.map(id => ideas.find(i => i.id === id)).filter(Boolean)
    : [];

  return (
    <div className="stage-view">
      <h3 className="stage-title">Idea Fusion</h3>

      {fo ? (
        <>
          <div className="stage-card fusion-result">
            <div className="stage-card-header">
              <Link2 size={18} />
              <span>Fusion Result</span>
            </div>
            <h4 className="fusion-title">{fo.selected_solution?.title}</h4>
            <p className="stage-text">{fo.selected_solution?.description || fo.executive_summary}</p>
            
            {fusionIdeas.length > 0 && (
              <div className="fusion-sources">
                <div className="fusion-sources-label">Sumber ide yang digabungkan:</div>
                {fusionIdeas.map(idea => (
                  <div key={idea.id} className="fusion-source-tag">
                    <Plus size={12} />
                    {idea.title}
                    <span className="fusion-source-agent">{idea.agent_type}</span>
                  </div>
                ))}
              </div>
            )}
          </div>

          {fo.how_combined && (
            <div className="stage-card">
              <div className="stage-card-header">
                <span>How They Were Combined</span>
              </div>
              <p className="stage-text">{fo.how_combined}</p>
            </div>
          )}
        </>
      ) : (
        <div className="stage-empty">
          <p>Menunggu proses Fusion Agent menggabungkan ide-ide terbaik menjadi kandidat solusi.</p>
        </div>
      )}
    </div>
  );
}
