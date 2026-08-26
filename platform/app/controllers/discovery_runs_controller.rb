# frozen_string_literal: true

class DiscoveryRunsController < ApplicationController
  before_action :require_login

  def create
    target = TargetSystem.find_by!(slug: params[:target_system_slug])
    require_owner!(target)
    return if performed?

    if target.discovery_runs.active.exists?
      return redirect_to(target, alert: "A discovery is already in progress.")
    end

    run = target.discovery_runs.create!(exploration_level: params.fetch(:exploration_level, 2))
    KafkaProducer.request_discovery!(run)
    redirect_to target, notice: "Discovery started.", status: :see_other
  end
end
