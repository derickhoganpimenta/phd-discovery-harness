# frozen_string_literal: true

class ApiKeysController < ApplicationController
  before_action :require_login
  before_action :set_target

  def create
    raw = ApiKey.generate_for!(user: current_user, target_system: @target, name: params[:name].presence || "Default")
    redirect_to @target, notice: "API key created (shown once): #{raw}"
  end

  def destroy
    key = @target.api_keys.find(params[:id])
    key.revoke!
    redirect_to @target, notice: "API key revoked."
  end

  private

  def set_target
    @target = TargetSystem.find_by!(slug: params[:target_system_slug])
    require_owner!(@target)
  end
end
