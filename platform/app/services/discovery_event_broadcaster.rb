# frozen_string_literal: true

class DiscoveryEventBroadcaster
  def self.stream_for(run_id)
    "discovery_run_#{run_id}"
  end

  def self.broadcast_log(run_id, log)
    ActionCable.server.broadcast(
      stream_for(run_id),
      { type: "log", log: log }
    )
  end

  def self.broadcast_status(run_id, payload)
    ActionCable.server.broadcast(
      stream_for(run_id),
      { type: "status" }.merge(payload)
    )
  end

  def self.broadcast_finished(run, target)
    broadcast_status(
      run.id,
      {
        run_status: run.status,
        target_status: target.status,
        active: false,
        finished: true,
        error_message: run.error_message,
        started_at: run.started_at&.iso8601,
        finished_at: run.finished_at&.iso8601
      }
    )
  end
end
