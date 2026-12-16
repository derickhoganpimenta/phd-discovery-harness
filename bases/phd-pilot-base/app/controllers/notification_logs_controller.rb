class NotificationLogsController < ApplicationController
  before_action :require_admin

  def index
    @notification_logs = NotificationLog.includes(:member).order(created_at: :desc)
  end

  def show
    @notification_log = NotificationLog.find(params[:id])
  end
end
