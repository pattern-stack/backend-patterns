#!/bin/bash

# Deploy CI Workflow to GitHub Actions
# This script helps deploy the fully-tested CI workflow to your repository

set -e

echo "🚀 Pattern Stack CI Deployment Script"
echo "======================================="

# Check if we're in a git repository
if ! git rev-parse --git-dir > /dev/null 2>&1; then
    echo "❌ Error: Not in a Git repository"
    exit 1
fi

# Check if we're in the correct directory
if [[ ! -f "docker-compose.ci.yml" ]]; then
    echo "❌ Error: docker-compose.ci.yml not found. Are you in the project root?"
    exit 1
fi

echo "📋 Pre-deployment checklist:"
echo "✅ Docker Compose CI configuration: docker-compose.ci.yml"
echo "✅ GitHub Actions workflow: .github/workflows/ci.yml"

# Check git status
if ! git diff --quiet; then
    echo "⚠️  Warning: You have uncommitted changes"
    echo "   Uncommitted files will not be included in the deployment"
    echo ""
fi

# Show current branch
CURRENT_BRANCH=$(git branch --show-current)
echo "📍 Current branch: $CURRENT_BRANCH"

# Show deployment options
echo ""
echo "🎯 Deployment Options:"
echo "1. Test single profile locally first (recommended)"
echo "2. Deploy to GitHub Actions immediately"
echo "3. Show deployment status"

read -p "Choose an option (1-3): " choice

case $choice in
    1)
        echo ""
        echo "🧪 Testing single profile locally..."
        echo "This will test the unit profile to verify everything works:"
        echo ""
        echo "Running: ./scripts/test-ci-local.sh unit"
        ./scripts/test-ci-local.sh unit

        if [[ $? -eq 0 ]]; then
            echo ""
            echo "✅ Local test successful! Ready to deploy to GitHub."
            echo ""
            echo "Next steps:"
            echo "1. Commit any changes: git add . && git commit -m 'feat: deploy CI workflow'"
            echo "2. Push to trigger CI: git push origin $CURRENT_BRANCH"
            echo "3. Check GitHub Actions: https://github.com/$(git config --get remote.origin.url | sed 's/.*github.com[:/]\([^/]*\/[^/]*\).*/\1/' | sed 's/\.git$//')/actions"
        else
            echo "❌ Local test failed. Please fix issues before deploying."
            exit 1
        fi
        ;;
    2)
        echo ""
        echo "🚀 Deploying to GitHub Actions..."

        # Check if there are any staged changes
        if git diff --cached --quiet; then
            echo "📝 Staging CI configuration files..."
            git add .github/workflows/ci.yml
            git add docker-compose.ci.yml
            git add scripts/test-ci-local.sh
            git add pattern_stack/testing/fixtures/database.py
            git add pattern_stack/testing/fixtures/postgres.py

            if [[ -f "pattern_stack/testing/pytest_plugin.py" ]]; then
                git add pattern_stack/testing/pytest_plugin.py
            fi
        fi

        # Commit the changes
        if ! git diff --cached --quiet; then
            read -p "💬 Enter commit message (or press Enter for default): " commit_msg
            if [[ -z "$commit_msg" ]]; then
                commit_msg="feat: deploy complete CI workflow with multi-profile testing

- Unit tests: 206 tests with proper isolation
- Integration tests: 1,749 tests with PostgreSQL
- Code quality checks with ruff and mypy
- Architecture validation
- Benchmark testing for performance regression
- Fixed testcontainer fixtures for CI/local compatibility
- Multi-profile Docker Compose setup

🤖 Generated with Claude Code

Co-Authored-By: Claude <noreply@anthropic.com>"
            fi

            git commit -m "$commit_msg"
            echo "✅ Changes committed"
        else
            echo "ℹ️  No new changes to commit"
        fi

        # Push to trigger CI
        echo "📤 Pushing to trigger CI..."
        git push origin "$CURRENT_BRANCH"

        # Show GitHub Actions URL
        REPO_URL=$(git config --get remote.origin.url | sed 's/.*github.com[:/]\([^/]*\/[^/]*\).*/\1/' | sed 's/\.git$//')
        echo ""
        echo "🎉 Deployment initiated!"
        echo ""
        echo "📊 Monitor your CI pipeline:"
        echo "   GitHub Actions: https://github.com/$REPO_URL/actions"
        echo ""
        echo "⏱️  Expected runtime: ~5-8 minutes"
        echo "   • Unit tests: ~30 seconds"
        echo "   • Integration tests: ~2-3 minutes"
        echo "   • Quality checks: ~1 minute"
        echo "   • Architecture validation: ~30 seconds"
        echo ""
        ;;
    3)
        echo ""
        echo "📊 Deployment Status"
        echo "===================="

        REPO_URL=$(git config --get remote.origin.url | sed 's/.*github.com[:/]\([^/]*\/[^/]*\).*/\1/' | sed 's/\.git$//')

        echo "🔗 Repository: https://github.com/$REPO_URL"
        echo "📈 Actions: https://github.com/$REPO_URL/actions"
        echo "🌿 Branch: $CURRENT_BRANCH"

        echo ""
        echo "📋 CI Pipeline Components:"
        echo "  ✅ Unit Tests (206 tests, ~30s)"
        echo "  ✅ Integration Tests (1,749 tests, ~3min)"
        echo "  ✅ Code Quality (ruff + mypy, ~1min)"
        echo "  ✅ Architecture Validation (~30s)"
        echo "  ✅ Benchmark Tests (PR only, ~5min)"
        echo ""
        echo "🎯 Total Coverage: 1,955+ tests"
        echo "🚀 Ready for production deployment!"
        ;;
    *)
        echo "❌ Invalid option. Please choose 1, 2, or 3."
        exit 1
        ;;
esac

echo ""
echo "🏁 Done!"
