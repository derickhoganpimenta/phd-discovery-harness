# frozen_string_literal: true

class ApiAccessEventBroadcaster
  def self.stream_for(slug)
    "api_access_#{slug}"
  end

  def self.broadcast_log(slug, log)
    ActionCable.server.broadcast(
      stream_for(slug),
      { type: "log", log: log }
    )
  end
end
