# frozen_string_literal: true

class DashboardController < ApplicationController
  before_action :require_login

  def show
    @targets = if current_user.admin?
      TargetSystem.includes(:owner).order(created_at: :desc)
    else
      TargetSystem.owned_by(current_user).order(created_at: :desc)
    end
  end
end
