import logging
import time
import asyncio
from typing import Dict, List, Optional, Any
from functools import wraps

try:
    from github import Github
    from github.GithubException import GithubException
except ImportError:
    # Fallback for development
    class Github:
        def __init__(self, *args, **kwargs):
            pass
    class GithubException(Exception):
        pass

from app.services.database import DatabaseService

logger = logging.getLogger(__name__)

def async_github_operation(func):
    """Decorator to make GitHub operations async"""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, func, *args, **kwargs)
    return wrapper

class GitHubService:

    @staticmethod
    @async_github_operation
    def _validate_token_sync(github_token: str, repo_url: str = None) -> Dict:
        """Validate GitHub token and check permissions (sync version)"""
        try:
            # Create GitHub client
            g = Github(github_token)

            # Test basic authentication
            user = g.get_user()
            logger.info(f"🔐 Token belongs to user: {user.login}")

            # Test token scopes
            rate_limit = g.get_rate_limit()
            logger.info(f"📊 Rate limit info: {rate_limit.core.remaining}/{rate_limit.core.limit}")

            # If repo URL provided, test repo access
            repo_info = {}
            if repo_url:
                try:
                    repo_parts = repo_url.replace('https://github.com/', '').replace('.git', '')
                    repo = g.get_repo(repo_parts)

                    # Test various permissions
                    permissions = {
                        'read': True,  # If we got here, we can read
                        'write': False,
                        'admin': False
                    }

                    try:
                        # Test if we can read branches
                        branches = list(repo.get_branches())
                        permissions['read_branches'] = True
                        logger.info(f"✅ Can read branches ({len(branches)} found)")

                        # Test if we can create branches
                        test_branch_name = f"test-permissions-{int(time.time())}"
                        try:
                            # Try to create a test branch
                            main_branch = repo.get_branch(repo.default_branch)
                            test_ref = repo.create_git_ref(f"refs/heads/{test_branch_name}", main_branch.commit.sha)
                            permissions['create_branches'] = True
                            logger.info(f"✅ Can create branches - test successful")

                            # Clean up test branch immediately
                            test_ref.delete()
                            logger.info(f"🧹 Cleaned up test branch")

                        except Exception as branch_error:
                            permissions['create_branches'] = False
                            logger.warning(f"❌ Cannot create branches: {branch_error}")

                    except Exception as e:
                        permissions['read_branches'] = False
                        permissions['create_branches'] = False
                        logger.warning(f"❌ Cannot read branches: {e}")

                    try:
                        # Check if we can write (without actually writing)
                        repo_perms = repo.permissions
                        permissions['write'] = repo_perms.push
                        permissions['admin'] = repo_perms.admin
                        logger.info(f"📋 Repo permissions: push={repo_perms.push}, admin={repo_perms.admin}")
                    except Exception as e:
                        logger.warning(f"⚠️ Could not check repo permissions: {e}")

                    repo_info = {
                        'name': repo.full_name,
                        'private': repo.private,
                        'permissions': permissions,
                        'default_branch': repo.default_branch
                    }

                except Exception as repo_error:
                    raise Exception(f'Cannot access repository: {str(repo_error)}')

            return {
                'status': 'success',
                'user': user.login,
                'repo': repo_info,
                'message': 'Token is valid and has repository access'
            }

        except Exception as e:
            logger.error(f"Token validation error: {str(e)}")
            raise Exception(f'Token validation failed: {str(e)}')

    @staticmethod
    async def validate_token(github_token: str, repo_url: str = None) -> Dict:
        """Validate GitHub token and check permissions"""
        return await GitHubService._validate_token_sync(github_token, repo_url)

    @staticmethod
    @async_github_operation
    def _create_pull_request_sync(task: Dict, pr_data: Dict, user_id: str) -> Dict:
        """Create a pull request by applying the saved patch (sync version)"""
        try:
            task_id = task['id']
            logger.info(f"🔍 PR creation requested for task: {task_id}")

            if task['status'] != 'completed':
                raise Exception('Task not completed yet')

            if not task.get('git_patch'):
                raise Exception('No patch data available for this task')

            # Get prompt from chat messages
            prompt = ""
            if task.get('chat_messages'):
                for msg in task['chat_messages']:
                    if msg.get('role') == 'user':
                        prompt = msg.get('content', '')
                        break

            pr_title = pr_data.get('title', f"Claude Code: {prompt[:50]}...")
            pr_body = pr_data.get('body', f"Automated changes generated by Claude Code.\n\nPrompt: {prompt}\n\nChanged files:\n" + '\n'.join(f"- {f}" for f in task.get('changed_files', [])))
            github_token = pr_data.get('github_token')

            if not github_token:
                raise Exception('github_token is required')

            logger.info(f"🚀 Creating PR for task {task_id}")

            # Extract repo info from URL
            repo_parts = task['repo_url'].replace('https://github.com/', '').replace('.git', '')

            # Create GitHub client
            g = Github(github_token)
            repo = g.get_repo(repo_parts)

            # Determine branch strategy
            base_branch = task['target_branch']
            pr_branch = f"claude-code-{task_id}"

            logger.info(f"📋 Creating PR branch '{pr_branch}' from base '{base_branch}'")

            # Get the latest commit from the base branch
            base_branch_obj = repo.get_branch(base_branch)
            base_sha = base_branch_obj.commit.sha

            # Create new branch for the PR
            try:
                # Check if branch already exists
                try:
                    existing_branch = repo.get_branch(pr_branch)
                    logger.warning(f"⚠️ Branch '{pr_branch}' already exists, deleting it first...")
                    repo.get_git_ref(f"heads/{pr_branch}").delete()
                    logger.info(f"🗑️ Deleted existing branch '{pr_branch}'")
                except:
                    pass  # Branch doesn't exist, which is what we want

                # Create the new branch
                new_ref = repo.create_git_ref(f"refs/heads/{pr_branch}", base_sha)
                logger.info(f"✅ Created branch '{pr_branch}' from {base_sha[:8]}")

            except Exception as branch_error:
                logger.error(f"❌ Failed to create branch '{pr_branch}': {str(branch_error)}")

                # Provide specific error messages
                error_msg = str(branch_error).lower()
                if "resource not accessible" in error_msg:
                    detailed_error = (
                        f"GitHub token lacks permission to create branches. "
                        f"Please ensure your token has 'repo' scope (not just 'public_repo'). "
                        f"Error: {branch_error}"
                    )
                elif "already exists" in error_msg:
                    detailed_error = f"Branch '{pr_branch}' already exists. Please try again or use a different task."
                else:
                    detailed_error = f"Failed to create branch '{pr_branch}': {branch_error}"

                raise Exception(detailed_error)

            # Apply the patch by creating/updating files
            logger.info(f"📦 Applying patch with {len(task.get('changed_files', []))} changed files...")

            # Parse and apply the git patch to the repository
            patch_content = task['git_patch']
            files_updated = GitHubService._apply_patch_to_repo(repo, pr_branch, patch_content, task)

            if not files_updated:
                raise Exception('Failed to apply patch - no file changes extracted')

            logger.info(f"✅ Applied patch, updated {len(files_updated)} files")

            # Create pull request
            pr = repo.create_pull(
                title=pr_title,
                body=pr_body,
                head=pr_branch,
                base=base_branch
            )

            # Update task with PR information
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(
                DatabaseService.update_task(task_id, user_id, {
                    'pr_branch': pr_branch,
                    'pr_number': pr.number,
                    'pr_url': pr.html_url
                })
            )
            loop.close()

            logger.info(f"🎉 Created PR #{pr.number}: {pr.html_url}")

            return {
                'status': 'success',
                'pr_url': pr.html_url,
                'pr_number': pr.number,
                'branch': pr_branch,
                'files_updated': len(files_updated)
            }

        except Exception as e:
            logger.error(f"Error creating PR: {str(e)}")
            raise

    @staticmethod
    async def create_pull_request(task: Dict, pr_data: Dict, user_id: str) -> Dict:
        """Create a pull request by applying the saved patch"""
        return await GitHubService._create_pull_request_sync(task, pr_data, user_id)

    @staticmethod
    def _apply_patch_to_repo(repo, branch: str, patch_content: str, task: Dict) -> List[str]:
        """Apply a git patch to a GitHub repository using the GitHub API"""
        try:
            logger.info(f"🔧 Parsing patch content...")

            # Parse git patch format to extract file changes
            files_to_update = {}
            current_file = None

            # Simplified patch parser
            lines = patch_content.split('\n')
            i = 0

            while i < len(lines):
                line = lines[i]

                # Look for file headers in patch format
                if line.startswith('--- a/') or line.startswith('--- /dev/null'):
                    # Next line should be +++ b/filename
                    if i + 1 < len(lines) and lines[i + 1].startswith('+++ b/'):
                        current_file = lines[i + 1][6:]  # Remove '+++ b/'
                        logger.info(f"📄 Found file change: {current_file}")

                        # Get the original file content if it exists
                        try:
                            file_obj = repo.get_contents(current_file, ref=branch)
                            original_content = file_obj.decoded_content.decode('utf-8')
                            logger.info(f"📥 Got original content for {current_file}")
                        except:
                            original_content = ""  # New file
                            logger.info(f"📝 New file: {current_file}")

                        # Skip to the actual diff content (after @@)
                        j = i + 2
                        while j < len(lines) and not lines[j].startswith('@@'):
                            j += 1

                        if j < len(lines):
                            # Apply the diff changes
                            new_content = GitHubService._apply_diff_to_content(original_content, lines[j:], current_file)
                            if new_content is not None:
                                files_to_update[current_file] = new_content
                                logger.info(f"✅ Prepared update for {current_file}")

                        i = j
                i += 1

            # Create a single commit with all file changes using GitHub's Tree API
            if not files_to_update:
                logger.warning("⚠️ No files to update")
                return []

            updated_files = []
            commit_message = f"Claude Code: {task.get('prompt', 'Automated changes')[:100]}"

            # Get prompt from chat messages if available
            if task.get('chat_messages'):
                for msg in task['chat_messages']:
                    if msg.get('role') == 'user':
                        commit_message = f"Claude Code: {msg.get('content', '')[:100]}"
                        break

            try:
                # Get the current commit to build upon
                current_commit = repo.get_commit(branch)

                # Create tree elements for all changed files
                tree_elements = []

                for file_path, new_content in files_to_update.items():
                    # Create a blob for the file content
                    blob = repo.create_git_blob(new_content, "utf-8")

                    # Add to tree elements
                    tree_elements.append({
                        "path": file_path,
                        "mode": "100644",  # Normal file mode
                        "type": "blob",
                        "sha": blob.sha
                    })

                    logger.info(f"📝 Prepared blob for {file_path}")
                    updated_files.append(file_path)

                # Create a new tree with all the changes
                new_tree = repo.create_git_tree(tree_elements, base_tree=current_commit.commit.tree)

                # Create a single commit with all the changes
                new_commit = repo.create_git_commit(
                    message=commit_message,
                    tree=new_tree,
                    parents=[current_commit.commit]
                )

                # Update the branch to point to the new commit
                ref = repo.get_git_ref(f"heads/{branch}")
                ref.edit(new_commit.sha)

                logger.info(f"✅ Created single commit {new_commit.sha[:8]} with {len(updated_files)} files")

            except Exception as commit_error:
                logger.error(f"❌ Failed to create single commit: {commit_error}")
                # Fallback to individual file updates
                logger.info("🔄 Falling back to individual file updates...")

                for file_path, new_content in files_to_update.items():
                    try:
                        # Check if file exists
                        try:
                            file_obj = repo.get_contents(file_path, ref=branch)
                            # Update existing file
                            repo.update_file(
                                path=file_path,
                                message=commit_message,
                                content=new_content,
                                sha=file_obj.sha,
                                branch=branch
                            )
                            logger.info(f"📝 Updated existing file: {file_path}")
                        except:
                            # Create new file
                            repo.create_file(
                                path=file_path,
                                message=commit_message,
                                content=new_content,
                                branch=branch
                            )
                            logger.info(f"🆕 Created new file: {file_path}")

                        updated_files.append(file_path)

                    except Exception as file_error:
                        logger.error(f"❌ Failed to update {file_path}: {file_error}")

            return updated_files

        except Exception as e:
            logger.error(f"💥 Error applying patch: {str(e)}")
            return []

    @staticmethod
    def _apply_diff_to_content(original_content: str, diff_lines: List[str], filename: str) -> Optional[str]:
        """Apply diff changes to original content - simplified implementation"""
        try:
            result_lines = []
            original_lines = original_content.split('\n') if original_content else []

            # Find the actual diff content starting from @@ line
            diff_start = 0
            for i, line in enumerate(diff_lines):
                if line.startswith('@@'):
                    diff_start = i + 1
                    break

            # Simple reconstruction: take context and + lines, skip - lines
            for line in diff_lines[diff_start:]:
                if line.startswith('+++') or line.startswith('---'):
                    continue
                elif line.startswith('+') and not line.startswith('+++'):
                    result_lines.append(line[1:])  # Remove the +
                elif line.startswith(' '):  # Context line
                    result_lines.append(line[1:])  # Remove the space
                elif line.startswith('-'):
                    continue  # Skip removed lines
                elif line.strip() == '':
                    continue  # Skip empty lines in diff
                else:
                    # Check if we've reached the next file
                    if line.startswith('diff --git') or line.startswith('--- a/'):
                        break

            # If we got content, return it, otherwise fall back to original
            if result_lines:
                return '\n'.join(result_lines)
            else:
                # Fallback: return original content (no changes applied)
                logger.warning(f"⚠️ Could not parse diff for {filename}, keeping original")
                return original_content

        except Exception as e:
            logger.error(f"❌ Error applying diff to {filename}: {str(e)}")
            return None