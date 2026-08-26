# frozen_string_literal: true

class ApiAccessChannel < ApplicationCable::Channel
  def subscribed
    target = TargetSystem.find_by(slug: params[:slug])
    return reject unless target
    return reject unless current_user&.admin? || target.owner_id == current_user.id

    stream_from ApiAccessEventBroadcaster.stream_for(target.slug)
  end
end
