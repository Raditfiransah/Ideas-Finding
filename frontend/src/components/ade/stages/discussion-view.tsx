'use client';

import React from 'react';
import { useDeliberationStore, DiscussionPost } from '../../../store/use-deliberation-store';
import { MessageSquare, ThumbsUp, ThumbsDown, CornerDownRight, Bot, Hourglass } from 'lucide-react';
import { Button } from '../../ui/button';

export default function DiscussionView() {
  const { discussionRounds, agents } = useDeliberationStore();

  const getAgentAvatar = (type: string) => {
    const ag = agents.find(a => a.name.toLowerCase().includes(type.toLowerCase()) || type.toLowerCase().includes(a.name.toLowerCase()));
    return ag ? ag.avatar : '🤖';
  };

  if (discussionRounds.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-center text-gray-500 py-16 gap-3">
        <Hourglass className="h-8 w-8 text-gray-700 animate-spin" />
        <p className="text-sm font-mono">Conducting multi-agent discussion rounds...</p>
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-5xl mx-auto p-4 text-left">
      {/* Banner */}
      <div className="glass-panel border-l-4 border-[#00cec9] p-5 rounded-r-xl rounded-l-md shadow-lg flex-shrink-0">
        <div className="flex items-start gap-3">
          <MessageSquare className="h-6 w-6 text-[#00cec9] flex-shrink-0 mt-0.5" />
          <div>
            <h2 className="text-base font-bold text-white mb-1">Cross-Review Forum Thread</h2>
            <p className="text-xs text-gray-400 font-mono leading-relaxed">
              Agents review each other's claims. To reduce bias, this stage uses a structured forum/thread layout with explicit evidence validation rules.
            </p>
          </div>
        </div>
      </div>

      {/* Rounds Container */}
      <div className="space-y-8">
        {discussionRounds.map((round) => (
          <div key={round.round} className="space-y-4">
            {/* Round divider title */}
            <div className="flex items-center gap-3">
              <span className="text-xs font-bold font-mono px-3 py-1 rounded-full bg-[#1e1e3f] text-[#00cec9] border border-[#2d2d5e]">
                DISCUSSION ROUND #{round.round}
              </span>
              <div className="flex-1 h-px bg-[#2d2d5e]/50" />
            </div>

            {/* Posts */}
            <div className="space-y-4">
              {round.posts.map((post) => (
                <div key={post.id} className="space-y-3">
                  {/* Single Post Container */}
                  <div className="glass-panel rounded-xl p-4 border border-[#2d2d5e]/30 shadow-md">
                    {/* Header: Agent + Timestamp */}
                    <div className="flex justify-between items-center mb-3 text-xs text-gray-400 font-mono">
                      <div className="flex items-center gap-2">
                        <div className="h-7 w-7 rounded-full bg-[#1e1e3f] border border-[#2d2d5e]/50 flex items-center justify-center text-sm">
                          {getAgentAvatar(post.agent_type)}
                        </div>
                        <span className="font-bold text-white uppercase">{post.agent_type}</span>
                        <span className="text-[10px] text-gray-500">· Senior Council</span>
                      </div>
                      <span>Elapsed: {post.timestamp}</span>
                    </div>

                    {/* Text content body */}
                    <p className="text-xs text-gray-200 font-mono leading-relaxed bg-[#050510]/30 p-3 rounded-lg border border-[#2d2d5e]/15 mb-3">
                      {post.text}
                    </p>

                    {/* Actions: +1/-1 and reply counts */}
                    <div className="flex items-center gap-4 text-xs font-mono">
                      <Button
                        variant="ghost"
                        size="sm"
                        className="text-[10px] h-6 px-2 text-[#00cec9] hover:bg-[#00cec9]/15 flex items-center gap-1 hover:text-white"
                      >
                        <ThumbsUp className="h-3 w-3" /> Support (+{post.votes})
                      </Button>
                      <Button
                        variant="ghost"
                        size="sm"
                        className="text-[10px] h-6 px-2 text-red-500 hover:bg-red-950/20 flex items-center gap-1 hover:text-white"
                      >
                        <ThumbsDown className="h-3 w-3" /> Oppose
                      </Button>
                      <span className="text-gray-600 font-mono">|</span>
                      <span className="text-gray-400 text-[10px] flex items-center gap-1">
                        <MessageSquare className="h-3.5 w-3.5" /> {post.replies.length} replies
                      </span>
                    </div>
                  </div>

                  {/* Replies Container */}
                  {post.replies.map((reply, rid) => (
                    <div key={rid} className="pl-6 md:pl-10 flex gap-2">
                      <CornerDownRight className="h-4 w-4 text-gray-600 flex-shrink-0 mt-2" />
                      <div className="flex-1 bg-[#14142b]/30 border border-[#2d2d5e]/20 rounded-xl p-3 flex flex-col gap-2 shadow-sm text-left">
                        <div className="flex items-center gap-2 text-xs font-mono">
                          <span className="text-sm leading-none">{getAgentAvatar(reply.agent)}</span>
                          <span className="font-bold text-gray-200 uppercase">{reply.agent}</span>
                          <span className="text-[10px] text-gray-500 font-normal">reply:</span>
                        </div>
                        <p className="text-xs text-gray-300 font-mono leading-relaxed bg-[#050510]/10 p-2.5 rounded border border-[#2d2d5e]/10">
                          {reply.text}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
