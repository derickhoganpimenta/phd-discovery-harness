# frozen_string_literal: true

class DiscoveryRunChannel < ApplicationCable::Channel
  def subscribed
    run = DiscoveryRun.find_by(id: params[:run_id])
    return reject unless run

    target = run.target_system
    return reject unless target
    return reject unless current_user&.admin? || target.owner_id == current_user.id

    stream_from DiscoveryEventBroadcaster.stream_for(run.id)
  end
end
