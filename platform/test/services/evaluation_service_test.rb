# frozen_string_literal: true

require "test_helper"

class EvaluationServiceTest < ActiveSupport::TestCase
  test "metrics calculates precision recall and f1" do
    metrics = EvaluationService.metrics(%w[Member User], %w[member user extra])

    assert_in_delta 0.666, metrics[:precision], 0.001
    assert_in_delta 1.0, metrics[:recall], 0.001
    assert metrics[:f1].positive?
    assert_equal 2, metrics[:true_positives]
  end

  test "metrics returns zero when both sets empty" do
    metrics = EvaluationService.metrics([], [])
    assert_equal 0.0, metrics[:precision]
    assert_equal 0.0, metrics[:recall]
    assert_equal 0.0, metrics[:f1]
  end

  test "run! creates evaluation report" do
    target = target_systems(:one)
    run = discovery_runs(:one)

    assert_difference "EvaluationReport.count", 1 do
      report = EvaluationService.run!(target_system: target, discovery_run: run)
      assert report.summary.present?
      assert report.metrics_json["entities"].present?
      assert report.metrics_json["operations"].present?
      assert report.metrics_json["transitions"].present?
      assert report.metrics_json["parameters"].present?
    end
  end

  test "run! raises when operational model missing" do
    target = target_systems(:custom)
    run = discovery_runs(:running)

    assert_raises(RuntimeError, "No operational model") do
      EvaluationService.run!(target_system: target, discovery_run: run)
    end
  end

  test "loads ground truth json file" do
    gt = EvaluationService.load_ground_truth
    assert gt["version"].present?
    assert gt["operations"].include?("member.list")
  end

  test "canonical_operations applies aliases" do
    aliases = { "member.search" => "member.list" }
    canonical = EvaluationService.canonical_operations(%w[member.search member.view], aliases)
    assert_includes canonical, "member.list"
    assert_includes canonical, "member.view"
  end

  test "transition_metrics_for scores discovered transitions" do
    ground_truth = EvaluationService.load_ground_truth
    discovered = [ { "entity" => "Membership", "from" => "active", "action" => "membership.suspend", "to" => "suspended" } ]
    metrics = EvaluationService.transition_metrics_for(discovered, ground_truth)
    assert metrics[:f1] >= 0.0
  end
end
